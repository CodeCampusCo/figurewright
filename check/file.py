"""Is a VRM 1.0 file whole, or the .glb of a thing that a hand holds? Required fields, and every index pointing at something that exists. python3 -I file.py model.vrm: a FAULT line for each fault and exit 1, or OK."""
import functools, json, math, os, struct, sys
from array import array
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../tool")); import cover

faults = []
def fault(*what): faults.append(" ".join(map(str, what)))
def finite(s): v = float(s); math.isfinite(v) or fault("the JSON holds a number that is not finite:", s); return v
b = open(sys.argv[1], "rb").read(); chunks = {}; at = 12
if b[:4] != b"glTF" or struct.unpack("<II", b[4:12]) != (2, len(b)): sys.exit("FAULT not a whole glTF 2 binary file")
while at < len(b): n, kind = struct.unpack("<II", b[at:at + 8]); chunks[kind] = b[at + 8:at + 8 + n]; at += 8 + n
g = json.loads(chunks[0x4E4F534A], parse_float=finite, parse_constant=finite); data = chunks.get(0x004E4942, b""); X = g.get("extensions", {}); V, B = X.get("VRMC_vrm", {}), X.get("VRMC_springBone", {})
N = g["nodes"]; up = {c: i for i, n in enumerate(N) for c in n.get("children", []) if isinstance(c, int)}; said = lambda i: f"{i} ({N[i].get('name')})" if 0 <= i < len(N) else i
def above(i, seen=()):   # the node and all that carry it
    return seen if i is None or i in seen else above(up.get(i), (*seen, i))

def index(where, i, table, of):
    if i is not None and not (type(i) is int and 0 <= i < len(table)): fault(where, "points at", of, i, "of", len(table)); return False
    return i is not None
def need(where, d, *keys):
    for k in keys:
        if d.get(k) in (None, "", [], {}): fault(where, "lacks", k)

# --- glTF: a field that ends in one of these names holds an index, or a list of them
HOLDS = {"scenes.nodes": "nodes", "nodes.children": "nodes", "nodes.mesh": "meshes", "nodes.skin": "skins", "skins.joints": "nodes", "skins.skeleton": "nodes", "skins.inverseBindMatrices": "accessors", "primitives.indices": "accessors", "primitives.material": "materials", "accessors.bufferView": "bufferViews", "bufferViews.buffer": "buffers", "textures.source": "images", "textures.sampler": "samplers", "images.bufferView": "bufferViews", "indices.bufferView": "bufferViews", "values.bufferView": "bufferViews"}   # the last two: of a sparse accessor
def walk(d, where, name):
    if isinstance(d, list):
        for i, x in enumerate(d): walk(x, f"{where}[{i}]", name)
    elif isinstance(d, dict):
        for k, v in d.items():
            if k == "extras": continue
            table = "accessors" if name in ("attributes", "targets") else "textures" if k == "index" and name.lower().endswith("texture") else HOLDS.get(f"{name}.{k}")
            if table: [fault(f"{where}.{k} is null") if i is None else index(f"{where}.{k}", i, g.get(table, []), table) for i in (v if isinstance(v, list) and k in ("nodes", "children", "joints") else [v])]
            else: walk(v, f"{where}.{k}", k)
for k in ("scenes", "nodes", "meshes", "skins", "materials", "accessors", "bufferViews", "textures", "images"): walk(g.get(k, []), k, k)
"scene" in g and g["scene"] is None and fault("scene is null"); index("scene", g.get("scene"), g.get("scenes", []), "scenes"); need("asset", g.get("asset", {}), "version")
for i, v in enumerate(g.get("bufferViews", [])):
    if v.get("byteOffset", 0) + v["byteLength"] > len(data): fault(f"bufferViews[{i}] reaches past the end of the data")
SIZE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}; TYPE = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}
@functools.cache
def values(i):
    """How many numbers a point of an accessor has, and all of them: zeros where it has no data, and over them what its sparse part names."""
    a = g["accessors"][i]; n, most = SIZE[a["type"]], a["count"]
    def part(at, kind, count, n=1):
        v = g["bufferViews"][at["bufferView"]]; s = at.get("byteOffset", 0); w = array(TYPE[kind]); size = n * w.itemsize; step = v.get("byteStride", size)
        if count and s + (count - 1) * step + size > v["byteLength"]: fault(f"accessors[{i}] reaches past the end of its bufferView"); w.frombytes(bytes(count * size)); return w
        odd = s % w.itemsize; s += v.get("byteOffset", 0); (odd or s % w.itemsize) and fault(f"accessors[{i}] begins between two numbers"); w.frombytes(data[s:s + count * size] if step == size else b"".join(data[s + k * step:s + k * step + size] for k in range(count))); return w
    w = part(a, a["componentType"], most, n) if "bufferView" in a else array(TYPE[a["componentType"]], [0]) * (most * n)
    if (p := a.get("sparse")) is None: return n, w
    count, at, new = p.get("count"), p.get("indices") or {}, p.get("values") or {}
    if type(count) is not int or not 0 < count <= most or at.get("componentType") not in (5121, 5123, 5125) or "bufferView" not in at.keys() & new.keys(): fault(f"accessors[{i}] has a sparse part whose count, indices or values are missing or impossible"); return n, w
    if any(g["bufferViews"][x["bufferView"]].keys() & {"byteStride", "target"} for x in (at, new)): fault(f"accessors[{i}] has sparse data with a byteStride or a target"); return n, w
    at, new = part(at, at["componentType"], count), part(new, a["componentType"], count, n)
    if at[-1] >= most or any(x >= y for x, y in zip(at, at[1:])): fault(f"accessors[{i}] has sparse indices that do not rise, or reach past its", most, "points"); return n, w
    for k, j in enumerate(at): w[j * n:j * n + n] = new[k * n:k * n + n]
    return n, w
if not faults:   # the numbers can be read only when the indices hold
    for i in range(len(g.get("accessors", []))):
        if not all(map(math.isfinite, values(i)[1])): fault(f"accessors[{i}] holds a number that is not finite")
    for node in N:
        if "mesh" not in node: continue
        m = g["meshes"][node["mesh"]]
        if any([*m.get("weights", []), *node.get("weights", [])]): fault(f"mesh {m.get('name')}", "begins with a shape already moved, before any expression")
        for k, p in enumerate(m["primitives"]):
            where = f"mesh {m.get('name')}[{k}]"; A = p["attributes"]; count = g["accessors"][A["POSITION"]]["count"]
            paint = g["materials"][p["material"]] if isinstance(p.get("material"), int) and p["material"] < len(g.get("materials", [])) else {}
            for t in [*paint.get("pbrMetallicRoughness", {}).values(), *paint.get("extensions", {}).get("VRMC_materials_mtoon", {}).values(), *paint.values()]:
                if isinstance(t, dict) and "index" in t and f"TEXCOORD_{t.get('texCoord', 0)}" not in A: fault(where, "lacks the texture coordinates", t.get("texCoord", 0), "that", paint.get("name"), "asks for")
            for name, i in [*A.items(), *[(f"target {t} {n}", i) for t, T in enumerate(p.get("targets", [])) for n, i in T.items()]]:
                if g["accessors"][i]["count"] != count: fault(where, name, "has", g["accessors"][i]["count"], "points, not", count)
            if "indices" in p and (most := max(values(p["indices"])[1], default=0)) >= count: fault(where, "has a corner at point", most, "of", count)
            if "skin" in node:
                if "JOINTS_0" not in A or "WEIGHTS_0" not in A: fault(where, "has a skin but no weights"); continue
                joints = len(g["skins"][node["skin"]]["joints"])
                if (most := max(values(A["JOINTS_0"])[1], default=0)) >= joints: fault(where, "follows joint", most, "of", joints)
                if g["accessors"][A["WEIGHTS_0"]]["componentType"] == 5126:
                    _, w = values(A["WEIGHTS_0"]); bad = sum(abs(sum(w[i:i + 4]) - 1) > 1e-3 for i in range(0, len(w), 4))
                    if bad: fault(where, bad, "points whose weights do not add up to 1")

# --- VRM
used = set(g.get("extensionsUsed", [])); found = set(X)
def names(d):
    if isinstance(d, dict): found.update(d.get("extensions") or {}); [names(v) for k, v in d.items() if k != "extras"]
    elif isinstance(d, list): [names(v) for v in d]
names({k: v for k, v in g.items() if k != "extensions"})
for n in sorted(found - used): fault("extension", n, "is not in extensionsUsed")
if sys.argv[1].endswith(".glb"):
    for i in g["scenes"][g.get("scene", 0)]["nodes"]:
        if N[i].keys() & {"translation", "rotation", "scale", "matrix"}: fault("node", said(i), "is moved or turned, so the origin is not its grip")
    for f in faults: print("FAULT", f)
    if faults: sys.exit(1)
    print("OK", len(N), "nodes,", len(g.get("materials", [])), "materials"); sys.exit()
if not V: fault("no VRMC_vrm part")
need("VRMC_vrm", V, "specVersion", "meta", "humanoid"); M = V.get("meta", {}); need("meta", M, "name", "authors", "licenseUrl"); index("meta.thumbnailImage", M.get("thumbnailImage"), g.get("images", []), "images"); shown = "no cover"
if M.get("thumbnailImage", 0) is None: fault("meta.thumbnailImage is null, not the number of an image")
if not faults and "thumbnailImage" in M:
    i = g["images"][M["thumbnailImage"]]; v = g["bufferViews"][i["bufferView"]] if i.get("bufferView") is not None else {}; at = v.get("byteOffset", 0)
    if "uri" in i or not v: fault("the cover is not in the file")
    elif i.get("mimeType") == "image/jpeg": shown = "a JPEG as cover, not looked at"
    else:
        try: wide = cover.square(data[at:at + v["byteLength"]]); shown = f"cover {wide} x {wide}"; i.get("mimeType") == "image/png" or fault("the cover is a PNG, but the file says", i.get("mimeType"))
        except ValueError as e: fault("the cover", e)
if any(not isinstance(a, str) or not a.strip() for a in M.get("authors") or []): fault("meta.authors holds an empty name")
CHOICE = {"avatarPermission": ("onlyAuthor", "onlySeparatelyLicensedPerson", "everyone"), "commercialUsage": ("personalNonProfit", "personalProfit", "corporation"), "creditNotation": ("required", "unnecessary"), "modification": ("prohibited", "allowModification", "allowModificationRedistribution")}
CHOICE.update((k, (False, True)) for k in ("allowRedistribution", "allowExcessivelyViolentUsage", "allowExcessivelySexualUsage", "allowPoliticalOrReligiousUsage", "allowAntisocialOrHateUsage"))
for k in M.keys() - CHOICE.keys() - {"name", "version", "authors", "copyrightInformation", "contactInformation", "references", "thirdPartyLicenses", "thumbnailImage", "licenseUrl", "otherLicenseUrl", "extensions", "extras"}: fault("meta has no field", k)
for k, may in CHOICE.items():
    if k in M and M[k] not in may: fault(f"meta.{k} is {M[k]!r}, not one of", *may)
H = {k: v.get("node") for k, v in V.get("humanoid", {}).get("humanBones", {}).items()}; both = lambda *n: [s + x for s in ("left", "right") for x in n]
for k in ["hips", "spine", "head", *both("UpperLeg", "LowerLeg", "Foot", "UpperArm", "LowerArm", "Hand")]:
    if k not in H: fault("humanoid lacks", k)
H = {k: i for k, i in H.items() if (i is not None or fault("humanoid", k, "has no node")) and index(f"humanoid {k}", i, N, "nodes")}
if len(set(H.values())) < len(H): fault("two humanoid bones share a node")
ROWS = [["hips", "spine", "chest", "upperChest", "neck", "head"], *[["hips", s + "UpperLeg", s + "LowerLeg", s + "Foot", s + "Toes"] for s in ("left", "right")], *[["hips", "spine", "chest", "upperChest", s + "Shoulder", s + "UpperArm", s + "LowerArm", s + "Hand"] for s in ("left", "right")],
        *[[s + "Hand", *[s + f + j for j in (("Metacarpal", "Proximal", "Distal") if f == "Thumb" else ("Proximal", "Intermediate", "Distal"))]] for s in ("left", "right") for f in ("Thumb", "Index", "Middle", "Ring", "Little")]]
for row in ROWS:
    row = [k for k in row if k in H]
    for a, c in zip(row, row[1:]):
        if H[a] not in above(H[c])[1:]: fault("humanoid", c, "does not hang from", a)
for kind, L in V.get("expressions", {}).items():
    for e, x in L.items() if kind in ("preset", "custom") else ():
        for q in x.get("morphTargetBinds", []):
            if q.get("node") is None: fault(f"expression {e} lacks a node"); continue
            if not index(f"expression {e}", q["node"], N, "nodes"): continue
            mesh = N[q["node"]].get("mesh"); P = g["meshes"][mesh]["primitives"] if isinstance(mesh, int) and mesh < len(g["meshes"]) else []
            if not P: fault(f"expression {e} binds node", said(q["node"]), "which has no mesh")
            elif q.get("index") is None: fault(f"expression {e} lacks a shape")
            else: index(f"expression {e}", q["index"], P[0].get("targets", []), "shapes")
        for q in x.get("materialColorBinds", []) + x.get("textureTransformBinds", []): index(f"expression {e}", q.get("material", -1), g.get("materials", []), "materials")
for a in V.get("firstPerson", {}).get("meshAnnotations", []): index("firstPerson", a.get("node", -1), N, "nodes")

# --- joints that turn with another
turns = {}
for i, n in enumerate(N):
    if (c := (n.get("extensions") or {}).get("VRMC_node_constraint")) is None: continue
    who = f"constraint of {said(i)}"; need(who, c, "constraint"); kinds = c.get("constraint") or {}
    if c.get("specVersion") != "1.0": fault(who, "has the specVersion", c.get("specVersion"))
    if len(kinds.keys() & {"roll", "aim", "rotation"}) != 1: fault(who, "must be one of roll, aim or rotation"); continue
    kind, k = next((a, b) for a, b in kinds.items() if a in ("roll", "aim", "rotation")); need(who, k, "source", *{"roll": ["rollAxis"], "aim": ["aimAxis"]}.get(kind, [])); w = k.get("weight", 1)
    if kind == "roll" and k.get("rollAxis") not in ("X", "Y", "Z"): fault(who, "has the axis", k.get("rollAxis"))
    if kind == "aim" and k.get("aimAxis") not in [s + a for s in ("Positive", "Negative") for a in "XYZ"]: fault(who, "has the axis", k.get("aimAxis"))
    if type(w) not in (int, float) or not 0 <= w <= 1: fault(who, "has a weight of", w)
    if i in H.values(): fault(who, "is on a humanoid bone, which the motion turns")
    if index(who, k.get("source"), N, "nodes"): turns[i] = k["source"]
for i, source in turns.items():
    if source in turns: fault(f"constraint of {said(i)}", "follows a joint that itself follows another")
waits = {i: {*above(source)} for i, source in turns.items()}      # a source stands once all that carries it does
while ready := [i for i, w in waits.items() if not w & waits.keys()]:
    for i in ready: del waits[i]
for i in waits: fault(f"constraint of {said(i)}", "waits for itself, or for joints that do: what it follows hangs from it, or they follow each other round")
for k, i in H.items():
    if "Twist" in str(N[i].get("name")): fault("humanoid", k, "is", said(i) + ", a joint that only helps the skin")

# --- springs
if B:
    need("VRMC_springBone", B, "specVersion"); C, G, S = (B.get(k, []) for k in ("colliders", "colliderGroups", "springs"))
    for k in ("colliders", "colliderGroups", "springs"):
        if B.get(k) == []: fault("VRMC_springBone has an empty list of", k)
    for i, c in enumerate(C):
        index(f"collider {i}", c.get("node", -1), N, "nodes"); shape = c.get("shape", {}); kinds = [k for k in ("sphere", "capsule") if k in shape]
        if len(kinds) != 1: fault("collider", i, "has no shape, or two")
        elif shape[kinds[0]].get("radius", 0) <= 0: fault("collider", i, "has no size")
    for i, q in enumerate(G):
        name = f"collider group {i} ({q.get('name')})"; need(name, q, "colliders")
        for c in q.get("colliders", []): index(name, c, C, "colliders")
    owner, centred = {}, []
    for i, s in enumerate(S):
        name = f"spring {i} ({s.get('name')})"; need(name, s, "joints"); J = [j.get("node", -1) for j in s.get("joints", [])]
        for k in s.get("colliderGroups", []): index(name, k, G, "collider groups")
        if s.get("colliderGroups") == []: fault(name, "has an empty list of collider groups")
        if not all([index(name, j, N, "nodes") for j in J]): continue
        for a, c in zip(J, J[1:]):
            if a not in above(c)[1:]: fault(name, "joint", said(c), "does not hang from", said(a))
        for j in [J[0], *(n for a, c in zip(J, J[1:]) for n in above(c)[:above(c).index(a)] if a in above(c))] if J else []:      # those that the list skips count too
            if owner.setdefault(j, i) != i: fault(name, "shares joint", said(j), "with spring", owner[j])
        for j in s.get("joints", []):
            for k, most in (("hitRadius", math.inf), ("stiffness", math.inf), ("gravityPower", math.inf), ("dragForce", 1)):
                if not 0 <= j.get(k, 0) <= most: fault(name, "joint", said(j["node"]), k, "is", j[k])
        if J and index(f"{name} center", s.get("center"), N, "nodes"):
            centred.append((i, name, s["center"]))
            if s["center"] not in above(J[0]): fault(name, "center", said(s["center"]), "does not carry the first joint")
    for i, name, c in centred:
        for j in [j for j in above(c) if owner.get(j, i) != i][:1]: fault(name, "center", said(c), "is or hangs from a joint of spring", owner[j])
for f in faults: print("FAULT", f)
if faults: sys.exit(1)
print("OK", len(N), "nodes,", len(g.get("materials", [])), "materials,", len(H), "humanoid bones,", len(B.get("colliders", [])), "colliders,", len(B.get("springs", [])), "springs,", shown)
