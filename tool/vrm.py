"""The VRM part of the file: bones, expressions, toon materials and springs, written into the .glb that Blender made."""
import bpy, json, re, struct, sys
from mathutils import Matrix, Vector
import lean

PRESET = "happy angry sad relaxed surprised aa ih ou ee oh blink blinkLeft blinkRight lookUp lookDown lookLeft lookRight neutral".split()   # the names VRM knows; any other is the character's own
NO = (False, True); TERMS = {"avatarPermission": ("onlyAuthor", "onlySeparatelyLicensedPerson", "everyone"), "commercialUsage": ("personalNonProfit", "personalProfit", "corporation"), "creditNotation": ("required", "unnecessary"), "modification": ("prohibited", "allowModification", "allowModificationRedistribution"),
    "allowRedistribution": NO, "allowExcessivelyViolentUsage": NO, "allowExcessivelySexualUsage": NO, "allowPoliticalOrReligiousUsage": NO, "allowAntisocialOrHateUsage": NO}   # the first of each is VRM's default
SAID = ("copyrightInformation", "contactInformation", "references", "thirdPartyLicenses", "otherLicenseUrl")   # terms in the owner's own words
def terms(S):
    """Whose character it is and what others may do with it."""
    own = S.get("terms", {}); who = S.get("authors")
    if not isinstance(who, list) or not who or not all(isinstance(a, str) and a.strip() for a in who): sys.exit('TERMS "authors" in parts.json needs a name: whose character is it?')
    for k, v in own.items():
        if k not in SAID and v not in TERMS.get(k, ()): sys.exit(f"TERMS {k}: {json.dumps(v)} is not possible; " + (f"give one of {json.dumps(TERMS[k])}" if k in TERMS else f"the terms are {', '.join([*TERMS, *SAID])}"))
    return {"authors": who, "licenseUrl": "https://vrm.dev/licenses/1.0/", **{k: v[0] for k, v in TERMS.items()}, **own}
def read_glb(path):
    d = open(path, "rb").read(); n = struct.unpack("<I", d[12:16])[0]
    return json.loads(d[20:20 + n]), d[20 + n + 8:]

def save(g, rest, out):
    j = json.dumps(g, ensure_ascii=False).encode(); j += b" " * (-len(j) % 4)
    size = 12 + 8 + len(j) + 8 + len(rest)
    open(out, "wb").write(struct.pack("<III", 0x46546C67, 2, size) + struct.pack("<II", len(j), 0x4E4F534A) + j + struct.pack("<II", len(rest), 0x004E4942) + rest); return size
first = lambda table, name: next(row[1:] for row in table if re.search(row[0], name))
def outline(S, name, x):
    """A material's line: its width, and its own colour, if one is given. x: what extras has for it."""
    return first(S["outline"], "skin" if "deep" in x else name)
def unseen(S, name, x): return bool(re.search(S["unlit"], name)) and not outline(S, name, x)[0]   # only light and outline show a material's normals. Left out of account: light from a sky or a probe, which even an unlit one takes by them
def toon(g, S, extras):
    """The materials that Blender wrote become toon materials. extras: material name -> its light and shade colours."""
    for row in S["edge"]:
        if len(row) > 2 and not (len(row) == 3 and type(row[2]) in (int, float) and 0 < row[2] <= 1): sys.exit(f"EDGE {row}: an entry is [pattern, edge, soft], soft above 0 and at most 1")
    lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    for m in g["materials"]:
        x = extras.get(m["name"], {}); pbr = m["pbrMetallicRoughness"]; tex = pbr.get("baseColorTexture"); base = pbr.get("baseColorFactor", [1, 1, 1, 1])[:3]
        light, shade = x.get("light", [1, 1, 1]), x.get("shade", [1, 1, 1]); unlit = re.search(S["unlit"], m["name"])
        ratio = [1, 1, 1] if unlit else [lin(l * s) / max(lin(l), 1e-4) for l, s in zip(light, shade)]
        wide, *line = outline(S, m["name"], x)   # line: the drawn line's own colour, if one is given
        if wide: wide += x.get("deep", 0)   # skin sunk under the nose's line draws the skin's outline from down there (tool/groove.py)
        edge, *soft = first(S["edge"], m["name"])   # soft: how far to either side of the edge light passes into shade, if given
        toon = {"specVersion": "1.0", "transparentWithZWrite": False, "renderQueueOffsetNumber": 0, "shadeColorFactor": [min(1, b * r) for b, r in zip(base, ratio)],
                "shadingShiftFactor": -edge, "shadingToonyFactor": 1 - soft[0] if soft else 0.95, "giEqualizationFactor": 0.9, "outlineWidthMode": "worldCoordinates" if wide else "none"}
        if tex: tex.pop("texCoord", None); toon["shadeMultiplyTexture"] = {"index": tex["index"]}   # one set of texture coordinates is all there is; Blender writes -1 for it when the mesh has been joined
        if wide: toon.update(outlineWidthFactor=wide, outlineColorFactor=[lin(c) for c in (line[0] if line else [l * 0.32 for l in light])], outlineLightingMixFactor=0.0)
        m["extensions"] = {"VRMC_materials_mtoon": toon}; m.pop("extras", None)
    g["extensionsUsed"] = sorted((set(g.get("extensionsUsed", [])) - {"KHR_materials_specular"}) | {"VRMC_materials_mtoon"})
def grip(e, bones):
    """Where the thing sits: the grip's frame in Blender's axes, and its place from the hand joint as a file says it: metres, y up, z forward, quaternion x, y, z, w."""
    G = e["grip"]; up, front, at = Vector(G["up"]).normalized(), Vector(G["front"]).normalized(), Vector(G["at"]); turn = Matrix((up.cross(front), up, front)).transposed(); q = turn.to_quaternion(); x, y, z = bones[e["with"]][1]
    gl = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
    return gl.inverted() @ Matrix.Translation(at) @ turn.to_4x4() @ gl, {"translation": [round(v, 6) for v in at - Vector((x, z, -y))], "rotation": [round(v, 7) for v in (q.x, q.y, q.z, q.w)]}
def thing(made, out, S, extras, e, place):
    """The held thing as a file of its own, and beside it where a hand holds it."""
    g, rest = read_glb(made); toon(g, S, extras); save(g, rest, out + ".glb")
    open(out + ".json", "w").write(json.dumps({"version": 1, "bone": e["with"], **place}) + "\n")

def write(made, out, S, bones, humanoid, extras, shapes, springs, pushers, held=(), turning={}, helpers={}):
    """extras: material name -> its light and shade colours. shapes: expression -> shape name. springs, pushers: what Chains.springs gives. held: (entry, place) of each thing in a hand. turning: what weights.rolls gives. helpers: what moves.own_joints gives."""
    g, rest = read_glb(made); node = {x["name"]: i for i, x in enumerate(g["nodes"])}
    gl = lambda v: [v[0], v[2], -v[1]]
    face_node = node.get("Face"); targets = g["meshes"][g["nodes"][face_node]["mesh"]].get("extras", {}).get("targetNames", []) if face_node is not None else []
    expressions = {e: {"morphTargetBinds": [{"node": face_node, "index": targets.index(k), "weight": 1.0}], "isBinary": False, "overrideBlink": "none", "overrideLookAt": "none", "overrideMouth": "none"} for e, k in shapes.items() if k in targets}
    toon(g, S, extras); rest = lean.shapes(g, rest, [unseen(S, m["name"], extras.get(m["name"], {})) for m in g["materials"]])
    node[None] = next(i for i, x in enumerate(g["nodes"]) if node["hips"] in x.get("children", []))   # what hangs on no bone is on the node above the hips, which stands at 0
    at = lambda b: bones[b][1] if b else Vector()
    PLANE = "VRMC_springBone_extended_collider"; level = lambda a, r: {"extensions": {PLANE: {"specVersion": "1.0", "shape": {"plane": {"offset": [round(c, 6) + 0.0 for c in gl(a + Vector((0, 0, r)))], "normal": [0, 1, 0]}}}}}   # a player that scales the figure need not scale the ball's radius
    shape = lambda b, a, t, r: {"node": node[b], "shape": {"capsule": {"offset": gl(a - at(b)), "tail": gl(t - at(b)), "radius": r}} if t else {"sphere": {"offset": gl(a - at(b)), "radius": r}}, **({} if b else level(a, r))}
    colliders = [shape(*c) for L in pushers.values() for c in L]; groups, n = [], 0
    for name, L in pushers.items(): groups.append({"name": name, "colliders": list(range(n, n + len(L)))}); n += len(L)
    swinging = [{"name": c, **({"center": node[centre]} if centre else {}), **({"colliderGroups": [list(pushers).index(k) for k in by]} if by else {}), "joints": [{"node": node[b], **d} for b, d in joints]} for c, centre, by, joints in springs]
    g["extensionsUsed"] = sorted({*g["extensionsUsed"], "VRMC_vrm"} | ({"VRMC_springBone"} if springs else set()) | ({PLANE} if any(not b for L in pushers.values() for b, *_ in L) else set()) | ({"VRMC_node_constraint"} if turning or any(c for *_, c in helpers.values()) else set()))
    for b, (_, _, c) in helpers.items():
        if c: kind, source, how = c; g["nodes"][node[b]].setdefault("extensions", {})["VRMC_node_constraint"] = {"specVersion": "1.0", "constraint": {kind: {"source": node[source], **how}}}
    for b, (_, _, source, share, roll) in turning.items(): g["nodes"][node[b]].setdefault("extensions", {})["VRMC_node_constraint"] = {"specVersion": "1.0", "constraint": {"roll": {"source": node[source], "rollAxis": "X", "weight": share}} if roll else {"rotation": {"source": node[source], "weight": share}}}
    if S.get("lift"): g["nodes"][node["hips"]]["extras"] = {"lift": S["lift"]}   # the page and the checks take it off to say a place as the scripts have it
    LOOKS = ("lookLeft", "lookRight", "lookUp", "lookDown"); gaze = {}
    if all(n in expressions for n in LOOKS):   # the eyes can turn: tell a player from where they look and at how many degrees they have gone all the way
        whites = [o.matrix_world @ o.data.vertices[i].co for o in [bpy.data.objects["Face"]] for f in o.data.polygons if o.material_slots[f.material_index].name.startswith("eye_white") for i in f.vertices]; side, up, down = S.get("gaze", [40, 30, 30]); far = lambda d: {"inputMaxValue": d, "outputScale": 1.0}
        gaze = {"lookAt": {"type": "expression", "offsetFromHeadBone": gl(Vector((0, sum(v.y for v in whites) / len(whites), sum(v.z for v in whites) / len(whites))) - bones["head"][1]), "rangeMapHorizontalInner": far(side), "rangeMapHorizontalOuter": far(side), "rangeMapVerticalUp": far(up), "rangeMapVerticalDown": far(down)}}
    for n in S.get("shut", ["blink"] if "blink" in expressions else []): expressions[n].update({**({"overrideLookAt": "blend"} if gaze else {}), **({} if n in ("blink", "blinkLeft", "blinkRight") else {"overrideBlink": "blend"})})   # closed eyes neither turn nor close again; a blink or wink that held blinking back would hold back itself
    if lacking := [n for n in PRESET[:11] if n not in expressions]: print("LACKING expressions that every player asks for:", *lacking)
    g.setdefault("extensions", {}).update({
        "VRMC_vrm": {"specVersion": "1.0", **gaze, "meta": {"name": S["name"], **terms(S)},
                     "humanoid": {"humanBones": {b: {"node": node[b]} for b in humanoid}}, "expressions": {"preset": {e: x for e, x in expressions.items() if e in PRESET}, **({"custom": own} if (own := {e: x for e, x in expressions.items() if e not in PRESET}) else {})}}})
    if springs: g["extensions"]["VRMC_springBone"] = {"specVersion": "1.0", **({"colliders": colliders, "colliderGroups": groups} if groups else {}), "springs": swinging}
    for e, place in held:   # hand > grip > thing, without a skin: a program can hide or swap what the grip carries
        name = e["grip"]["name"]; g["nodes"].append({"name": e["with"] + "Grip", **place}); g["nodes"][node[e["with"]]].setdefault("children", []).append(len(g["nodes"]) - 1)
        if name in node: g["nodes"][-1]["children"] = [node[name]]; [x["nodes"].remove(node[name]) for x in g["scenes"]]
    size = save(g, rest, out)
    print("REPORT", size // 1024, "KB", len(g["materials"]), "materials", len(humanoid), "humanoid bones", len(springs), "chains", targets)
