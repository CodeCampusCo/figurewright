"""Parts of a character -> VRM 1.0. blender -b --factory-startup --python assemble.py -- parts.json out.vrm"""
import bpy, json, math, os, re, struct, sys, tempfile
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fit, sheet

spec_path, out = sys.argv[sys.argv.index("--") + 1:]
S = json.load(open(spec_path)); here = os.path.dirname(os.path.abspath(spec_path))
file_ = os.path.join(here, "out/hands.json"); fingers = json.load(open(file_)) if os.path.exists(file_) else {}   # where the hands put the finger joints
clamp = lambda x: max(0.0, min(1.0, x))
smooth = lambda x: clamp(x) ** 2 * (3 - 2 * clamp(x))

def read_glb(path):
    d = open(path, "rb").read(); n = struct.unpack("<I", d[12:16])[0]
    return json.loads(d[20:20 + n]), d[20 + n + 8:]

sources = [os.path.join(here, p) for p in ([S["source"]] if isinstance(S["source"], str) else S["source"])]   # one file for each part
extras = {m["name"]: m.get("extras", {}) for p in sources for m in read_glb(p)[0]["materials"]}
bpy.ops.wm.read_factory_settings(use_empty=True)
for p in sources: bpy.ops.import_scene.gltf(filepath=p)
for m in [m for m in bpy.data.materials if m.name[-4:-3] == "." and m.name[:-4] in bpy.data.materials]: m.user_remap(bpy.data.materials[m.name[:-4]]); bpy.data.materials.remove(m)   # parts share their colours
for o in list(bpy.data.objects):
    if o.type != "MESH" or not re.search(S["keep"], o.name): bpy.data.objects.remove(o)
meshes = list(bpy.data.objects)
bpy.context.view_layer.update()
for o in meshes:   # bake the places in: weights and chains are worked out in the character's own space
    m = o.matrix_world.copy(); o.parent = None; o.matrix_world.identity(); o.data.transform(m)

# --- where the bones go
bones = {k: (p, Vector(v)) for k, (p, v) in (S.get("bones") or {**sheet.bones(sheet.measure(here)), **fingers}).items()}
for k, (p, v) in list(bones.items()):
    if k.startswith("left"): bones["right" + k[4:]] = (p.replace("left", "right"), Vector((-v.x, v.y, v.z)))
humanoid = list(bones); U = round(bones["head"][1].z / 1.335, 4)   # the lengths below were found on a figure whose head joint is that high
chains = {}
def chain(name, points, root="head"):
    chains[name] = [f"{name}_{i}" for i in range(len(points))]
    for i, p in enumerate(points): bones[f"{name}_{i}"] = (root if i == 0 else f"{name}_{i-1}", p)
weights = {o.name: None for o in meshes}
def along(points_z, z, up, ease=smooth):
    """Shares of the chain's bones at height z; the last joint is only the tip."""
    zs = points_z if up else [-p for p in points_z]; z = z if up else -z
    if z <= zs[0]: return {"head": 1.0}
    f = next((i + (z - zs[i]) / (zs[i + 1] - zs[i]) for i in range(len(zs) - 1) if z < zs[i + 1]), len(zs) - 1 - 1e-6)
    i = min(int(f), len(zs) - 2); t = ease(f - i)
    before = "head" if i == 0 else i - 1
    return {before: 1 - t, i: t} if i else {"head": 1 - t, 0: t}

# a lock made along a guide has a chain of its own on that guide, its joints closer together towards the tip
guides = {k: v for k, v in json.load(open(os.path.join(here, S["guides"]["file"]))).items() if any(o.name.split("_Art")[0] == k for o in meshes)} if "guides" in S else {}
def guide_weight(line, at, name):
    seg = list(zip(line, line[1:])); start = [0]
    for a, b in seg: start.append(start[-1] + (b - a).length)
    def f(p):
        best = min(((p - a - (b - a) * (k := clamp((p - a).dot(b - a) / max((b - a).length_squared, 1e-12)))).length, s + k * (b - a).length) for (a, b), s in zip(seg, start))[1]
        return {(k if k == "head" else f"{name}_{k}"): w for k, w in along([-x for x in at], -best, False, clamp).items()}
    return f
for name, line in guides.items():
    G = S["guides"]; line = [Vector(p) for p in line]; run = [0]
    for a, b in zip(line, line[1:]): run.append(run[-1] + (b - a).length)
    from_ = next(r for r, p in zip(run, line) if p.z < G["from"]); n = G["joints"]; share = [(1 - G["closer"] * i / (n - 2)) for i in range(n - 1)]; at = [from_ + (run[-1] - from_) * sum(share[:i]) / sum(share) for i in range(n)]
    def spot(d):
        i = min(next((i for i in range(len(run) - 1) if d <= run[i + 1]), len(run) - 2), len(run) - 2); return line[i].lerp(line[i + 1], (d - run[i]) / max(run[i + 1] - run[i], 1e-9))
    chain(name, [spot(d) for d in at])
    for o in meshes:
        if o.name.split("_Art")[0] == name: weights[o.name] = guide_weight(line, at, name)
for name, c in S.get("own_chains", {}).items():
    group = [o for o in meshes if re.search(c["parts"], o.name)]
    pts = [v.co for o in group for v in o.data.vertices]; up = c.get("up", False)
    end = max(p.z for p in pts) if up else min(p.z for p in pts); n = c["joints"]
    zs = [c["from"] + (end - c["from"]) * i / (n - 1) for i in range(n)]; half = abs(zs[1] - zs[0]) / 2
    line = []
    for z in zs:
        near = [p for p in pts if abs(p.z - z) < half]; m = sum(near, Vector()) / len(near); line.append(Vector((m.x, m.y, z)))
    chain(name, line)
    for o in group:
        weights[o.name] = lambda p, zs=zs, up=up, name=name: {(k if k == "head" else f"{name}_{k}"): w for k, w in along(zs, p.z, up).items()}

R = S.get("ring"); back = [o for o in meshes if R and re.search(R["parts"], o.name)]; rays = []
if back:   # hair without a guide of its own: chains round the head
    cx, cy = R["centre"]
    angle = lambda p: math.degrees(math.atan2(p.x - cx, p.y - cy))   # 0 straight behind
    reach = 180 - R["front_gap"]; n = R["chains"]; n_z = R["joints"]
    rays = [-reach + 2 * reach * i / (n - 1) for i in range(n)]; ring_z = [R["from"] + (R["to"] - R["from"]) * i / (n_z - 1) for i in range(n_z)]
    pts = [v.co for o in back for v in o.data.vertices]
    for i, a in enumerate(rays):
        line = []
        for z in ring_z:
            near = sorted(math.hypot(p.x - cx, p.y - cy) for p in pts if abs(p.z - z) < 0.02 and abs(angle(p) - a) < reach / (n - 1))
            r = near[len(near) // 2] if near else math.hypot(line[-1].x - cx, line[-1].y - cy)
            line.append(Vector((cx + math.sin(math.radians(a)) * r, cy + math.cos(math.radians(a)) * r, z)))
        chain(f"back{i}", line)
    def ring_weight(p):
        f = clamp((angle(p) + reach) / (2 * reach)) * (n - 1); i = min(int(f), n - 2); t = f - i; w = {}
        for k, s in along(ring_z, p.z, False).items():
            if k == "head": w["head"] = w.get("head", 0) + s
            else:
                for j, q in ((i, 1 - t), (i + 1, t)): w[f"back{j}_{k}"] = s * q
        return w
    for o in back: weights[o.name] = ring_weight
fitted = []
if guides:   # what the clothes and the skin fill, on the chest and on the upper arms
    skin = [o for o in meshes if re.search(S["whole"], o.name)]; worn = skin + [o for o in meshes if re.search(S["guides"]["cloth"], o.name)]
    all_ = fit.tree(worn, lambda c: True); fitted = [("chest", Vector(a), None if b is None else Vector(b), float(r)) for a, b, r in fit.fill(fit.seen(all_), all_, S["guides"]["colliders"])]
    for side in ("left", "right"):
        a, b = bones[side + "UpperArm"][1], bones[side + "LowerArm"][1]; a = a.lerp(b, .12); far = [all_.ray_cast(a.lerp(b, k) + d * .3, -d) for k in (.1, .3, .5, .7, .9) for d in (Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((0, 1, 0)))]
        fitted.append((side + "UpperArm", a, b, sorted(.3 - h[3] for h in far if h[0])[4]))
    solid = [(b, Vector(a), Vector(t) if t else None, r) for b, a, t, r in S.get("colliders", [])[:2]] + fitted
    for i, a in enumerate(rays):   # the ring's joints stand clear of what they are tested against
        d = Vector((math.sin(math.radians(a)), math.cos(math.radians(a)), 0))
        for b in chains[f"back{i}"]:
            p = bones[b][1]
            while fit.room(p, solid) < .006: p = p + d * .002
            bones[b] = (bones[b][0], p)
hung = S.get("skirt", {}).get("chains") if any(re.search(S["skirt"]["parts"], o.name) for o in meshes if "skirt" in S) else None
if hung:   # a skirt hangs from the hips by chains all round; the legs push it from inside
    K = S["skirt"]; cloth = [v.co for o in meshes if re.search(K["parts"], o.name) for v in o.data.vertices]; hem = min(p.z for p in cloth); hz = [K["from"] + (hem - K["from"]) * i / (K["joints"] - 1) for i in range(K["joints"])]; turn = lambda p: math.atan2(p.x, -p.y) % (2 * math.pi)
    for i in range(hung):
        a = 2 * math.pi * (i + .5) / hung; line = []
        for z in hz:
            near_ = sorted(math.hypot(p.x, p.y) for p in cloth if abs(p.z - z) < .02 and abs((turn(p) - a + math.pi) % (2 * math.pi) - math.pi) < math.pi / hung); r = near_[len(near_) // 2]; line.append(Vector((math.sin(a) * r, -math.cos(a) * r, z)))
        chain(f"skirt{i}", line, "hips" if math.cos(a) < K.get("follow", 2) else "leftUpperLeg" if a < math.pi else "rightUpperLeg")   # the front is carried by the thighs, the back hangs from the hips
    def skirt_chain_weight(p):
        f = (turn(p) / (2 * math.pi) * hung - .5) % hung; i = int(f) % hung; t = f - int(f); w = {}
        for k, s in along(hz, p.z, False, clamp).items():
            if k == "head": w["hips"] = w.get("hips", 0) + s
            else:
                for j, q in ((i, 1 - t), ((i + 1) % hung, t)): w[f"skirt{j}_{k}"] = w.get(f"skirt{j}_{k}", 0) + s * q
        return w
    legs_ = []   # each thigh and calf as short capsules as thick as the skin there
    skin_ = [v.co for o in meshes if re.search(S["whole"], o.name) for v in o.data.vertices]
    for side, sx in (("left", 1), ("right", -1)):
        for bone, end in (("UpperLeg", "LowerLeg"), ("LowerLeg", "Foot")):
            a, b = bones[side + bone][1], bones[side + end][1]
            for f0, f1 in (((.12, .4), (.4, .7), (.7, 1)) if bone == "UpperLeg" else ((0, .35),)):
                p, q = a.lerp(b, f0), a.lerp(b, f1); far = sorted(math.hypot(v.x - (p.x + (q.x - p.x) * t), v.y - (p.y + (q.y - p.y) * t)) for v in skin_ if v.x * sx > .004 and q.z < v.z < p.z for t in [(p.z - v.z) / max(p.z - q.z, 1e-6)]); J = [bones[b][1] for c in chains if c.startswith("skirt") for b in chains[c][1:]]; gap = lambda v: (v - (p + (q - p) * max(0, min(1, (v - p).dot(q - p) / (q - p).length_squared)))).length
                legs_.append((side + bone, p, q, min([far[int(len(far) * .8)]] + [gap(v) - K["hit"][0] - .001 for v in J])))   # never holding a joint at rest
neck_low, neck_high = bones["neck"][1].z, bones["head"][1].z
def neck_weight(p):
    t = (p.z - neck_low) / (neck_high - neck_low)
    return {"chest": 1 - smooth(t * 2), "neck": smooth(t * 2) * (1 - smooth(t * 2 - 1)), "head": smooth(t * 2 - 1)}

arm = bpy.data.objects.new("Armature", bpy.data.armatures.new("Armature")); bpy.context.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT")
# --- the body: one field over space, so that every layer at a place moves alike. Each step passes from one bone to the next over a stretch round the joint.
def trunk_weight(p):   # "trunk": "even" in parts.json spreads the bend over the whole belly: for a stout body, and under anything stiff
    step = lambda joint, half: smooth((p.z - bones[joint][1].z + half) / (2 * half))
    if S.get("trunk") == "even": low, high = bones["spine"][1].z - .08 * U, bones["chest"][1].z + .08 * U; t = smooth((p.z - low) / (high - low)); return {"hips": (1 - t) ** 2, "spine": 2 * t * (1 - t), "chest": t * t}
    chest, spine = step("chest", .05 * U), step("spine", .04 * U); return {"chest": chest, "spine": (1 - chest) * spine, "hips": (1 - chest) * (1 - spine)}
def body_weight(p):
    side = "left" if p.x > 0 else "right"; B = lambda n: bones[n][1]; at = lambda n: B(side + n); x, z = abs(p.x), p.z; step = lambda v, joint, half: smooth((v - joint + half) / (2 * half))
    w = {}; half, below, rise = S.get("armpit", (.035, .11, .05))   # over what width the trunk passes into the arm, sideways and upwards: wide enough, or a raised arm turns the fold in front of it inside out
    def give(b, s):
        if s > 0: w[b] = w.get(b, 0) + s
    arm_ = step(x, abs(at("UpperArm").x), half * U) * max(smooth((z - at("UpperArm").z + below * U) / (rise * U)), smooth((x - abs(at("UpperArm").x) - .03 * U) / (.04 * U)) * smooth((z - at("UpperArm").z + (below + .09) * U) / (rise * U)))   # the second: the underside of a thick sleeve, but not hips or a hem that reach out under the arm
    low, hand = step(x, abs(at("LowerArm").x), .035 * U), step(x, abs(at("Hand").x), .012 * U)
    give(side + "UpperArm", arm_ * (1 - low)); give(side + "LowerArm", arm_ * low * (1 - hand)); give(side + "Hand", arm_ * low * hand); rest = 1 - arm_
    for b, s in trunk_weight(p).items(): give(b, rest * s)
    return w
def leg_weight(p):
    side = "left" if p.x > 0 else "right"; at = lambda n: bones[side + n][1].z; low, foot = 1 - smooth((p.z - at("LowerLeg") + .04 * U) / (.08 * U)), 1 - smooth((p.z - at("Foot") + .02 * U) / (.05 * U))
    return {side + "UpperLeg": 1 - low, side + "LowerLeg": low * (1 - foot), side + "Foot": low * foot}
def whole_weight(p):   # trunk, arms and legs in one skin: the hips pass into the thighs round the hip joint
    s = smooth((bones["leftUpperLeg"][1].z + .04 * U - p.z) / (.17 * U)); w = {b: v * (1 - s) for b, v in body_weight(p).items()}; l = smooth(p.x / (S.get("crotch", .03) * U) + .5)   # "crotch": over what width the left leg passes into the right
    for q, k in ((Vector((abs(p.x), p.y, p.z)), l), (Vector((-abs(p.x) - 1e-6, p.y, p.z)), 1 - l)):
        for b, v in leg_weight(q).items(): w[b] = w.get(b, 0) + v * k * s
    return w
def worn_weight(o, body):   # cloth goes with the skin nearest to it, evened out where that jumps from trunk to arm
    skin = BVHTree.FromPolygons([v.co[:] for v in body.data.vertices], [p.vertices[:] for p in body.data.polygons]); names = list(bones); W = np.zeros((len(o.data.vertices), len(names))); E = np.array([e.vertices[:] for e in o.data.edges])
    for v in o.data.vertices:
        for b, w in whole_weight(skin.find_nearest(v.co)[0]).items(): W[v.index, names.index(b)] = w
    many = np.bincount(E.ravel(), minlength=len(W))[:, None]
    for _ in range(4):
        near = np.zeros_like(W); np.add.at(near, E[:, 0], W[E[:, 1]]); np.add.at(near, E[:, 1], W[E[:, 0]]); W = W / 2 + near / many / 2
    return lambda i: {b: w for b, w in zip(names, W[i].tolist()) if w > 0}
def skirt_weight(p):   # passes from hips to thighs exactly as the skin beneath it does
    give = smooth((bones["leftUpperLeg"][1].z + .04 * U - p.z) / (.17 * U)); left = smooth(p.x / (.12 * U) + .5)
    return {"hips": 1 - give, "leftUpperLeg": give * left, "rightUpperLeg": give * (1 - left)}
def digit_weight(names):
    line = [bones[n][1] for n in names]; ahead = (line[-1] - line[-2]).normalized()
    def f(p):
        w, left = {}, 1.0
        for i in (2, 1, 0):
            d = (line[i + 1] - line[i]).normalized() if i < 2 else ahead; s = smooth((p - line[i]).dot(d) / .012 + .5); w[names[i]] = left * s; left *= 1 - s
        w[bones[names[0]][0]] = left; return w
    return f
def by_name(name):
    for pattern, names in S.get("digits", {}).items():
        if re.search(pattern, name): return digit_weight(names)
    for pattern, f in ((S.get("whole"), whole_weight), (S.get("wear"), whole_weight), (S.get("stiff"), trunk_weight), (S.get("skirt", {}).get("parts"), skirt_chain_weight if hung else skirt_weight), (S.get("legs"), leg_weight), (S.get("body"), body_weight)):
        if pattern and re.search(pattern, name): return f
for k, (p, v) in bones.items():
    b = arm.data.edit_bones.new(k); b.head = v; b.tail = v + Vector((0, 0, 0.03))   # all bones share the world's axes
for k, (p, v) in bones.items():
    if p: arm.data.edit_bones[k].parent = arm.data.edit_bones[p]
bpy.ops.object.mode_set(mode="OBJECT")
for o in meshes:   # where cloth covers the skin, the skin draws back a little, so that it cannot show in a bend
    if S.get("whole") and re.search(S["whole"], o.name):
        outward = [v.normal.copy() for v in o.data.vertices]
        for v, d in zip(o.data.vertices, outward): v.co -= d * .004 * U * smooth((v.co.z - .56 * U) / (.08 * U)) * (1 - smooth((v.co.z - 1.235 * U) / (.02 * U)) * (abs(v.co.x) < .09 * U))
skin_ = next((o for o in meshes if S.get("whole") and re.search(S["whole"], o.name)), None)
for o in meshes:
    f = weights[o.name] or by_name(o.name) or (neck_weight if o.name == "Neck" else (lambda p: {"head": 1.0}) if re.search(S["face"] + "|^Hair|^ArtHair", o.name) else (lambda p: {"chest": 1.0}))
    worn = worn_weight(o, skin_) if skin_ and S.get("wear") and re.search(S["wear"], o.name) else None
    o.vertex_groups.clear(); groups = {}
    for v in o.data.vertices:
        for b, w in (worn(v.index) if worn else f(v.co)).items():
            if w > 1e-4: groups.setdefault(b, o.vertex_groups.get(b) or o.vertex_groups.new(name=b)).add([v.index], w, "REPLACE")

# --- fewer meshes: the face with its shapes, the hair, the clothes. Only the shapes that an expression uses are kept.
PRESET = "happy angry sad relaxed surprised aa ih ou ee oh blink blinkLeft blinkRight lookUp lookDown lookLeft lookRight neutral".split()   # the names VRM knows; any other is the character's own
shapes = S.get("expressions") or {k.name: k.name for o in meshes if o.data.shape_keys for k in o.data.shape_keys.key_blocks[1:]}   # by default every shape the face has
used = set(shapes.values())
def join(name, group):
    bpy.ops.object.select_all(action="DESELECT")
    for o in group:
        o.select_set(True)
        if o.data.shape_keys:
            for k in list(o.data.shape_keys.key_blocks)[1:]:
                k.value = 0
                if k.name not in used: o.shape_key_remove(k)
    bpy.context.view_layer.objects.active = next((o for o in group if o.data.shape_keys), group[0]); bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = o.data.name = name; o.parent = arm
    o.modifiers.new("Armature", "ARMATURE").object = arm; return o
is_hair = lambda o: re.search("^Hair|^ArtHair", o.name)
groups = {"Face": [o for o in meshes if re.search(S["face"], o.name)]}
groups["Hair"] = [o for o in meshes if is_hair(o)]
groups["Clothes"] = [o for o in meshes if o not in groups["Face"] and not is_hair(o)]
for name, group in groups.items():
    if group: join(name, group)
tmp = os.path.join(tempfile.mkdtemp(), "body.glb")
bpy.ops.export_scene.gltf(filepath=tmp, export_format="GLB", export_animations=False, export_morph=True, export_morph_normal=True, export_skins=True, export_all_influences=False, export_apply=False)

# --- the VRM part of the file
g, rest = read_glb(tmp); node = {x["name"]: i for i, x in enumerate(g["nodes"])}
gl = lambda v: [v[0], v[2], -v[1]]
face_node = node.get("Face"); targets = g["meshes"][g["nodes"][face_node]["mesh"]].get("extras", {}).get("targetNames", []) if groups["Face"] else []
expressions = {e: {"morphTargetBinds": [{"node": face_node, "index": targets.index(k), "weight": 1.0}], "isBinary": False, "overrideBlink": "none", "overrideLookAt": "none", "overrideMouth": "none"} for e, k in shapes.items() if k in targets}
first = lambda table, name: next(v for r, v in table if re.search(r, name))
lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
for m in g["materials"]:
    x = extras.get(m["name"], {}); pbr = m["pbrMetallicRoughness"]; tex = pbr.get("baseColorTexture"); base = pbr.get("baseColorFactor", [1, 1, 1, 1])[:3]
    light, shade = x.get("light", [1, 1, 1]), x.get("shade", [1, 1, 1]); unlit = re.search(S["unlit"], m["name"])
    ratio = [1, 1, 1] if unlit else [lin(l * s) / max(lin(l), 1e-4) for l, s in zip(light, shade)]
    wide = first(S["outline"], m["name"])
    toon = {"specVersion": "1.0", "transparentWithZWrite": False, "renderQueueOffsetNumber": 0, "shadeColorFactor": [min(1, b * r) for b, r in zip(base, ratio)],
            "shadingShiftFactor": -first(S["edge"], m["name"]), "shadingToonyFactor": 0.95, "giEqualizationFactor": 0.9, "outlineWidthMode": "worldCoordinates" if wide else "none"}
    if tex: toon["shadeMultiplyTexture"] = {"index": tex["index"]}
    if wide: toon.update(outlineWidthFactor=wide, outlineColorFactor=[lin(l * 0.32) for l in light], outlineLightingMixFactor=0.0)
    m["extensions"] = {"VRMC_materials_mtoon": toon}; m.pop("extras", None)
tuned = bool(chains) and "guides" in S
table = [(b, Vector(a), Vector(t) if t else None, r) for b, a, t, r in S.get("colliders", [])]; plain = len(table); table += fitted; worn_ = len(table); table += legs_ if hung else []
colliders = [{"node": node[b], "shape": {"capsule": {"offset": gl(Vector(a) - bones[b][1]), "tail": gl(Vector(t) - bones[b][1]), "radius": r}} if t else {"sphere": {"offset": gl(Vector(a) - bones[b][1]), "radius": r}}} for b, a, t, r in table]
def swing(b, names):
    """The pull back to rest grows with the bone's length: the same pull on a short bone snaps it back and it shakes."""
    G = S["skirt"] if names[0].startswith("skirt") else S["guides"]; i = min(names.index(b), len(names) - 2); k = G["pull"] * (bones[names[i + 1]][1] - bones[names[i]][1]).length * 60; return {"stiffness": round(k, 3), "gravityPower": round(G.get("gravity", .1) * k, 3), "dragForce": G["drag"]}
if tuned:   # each joint is as thick as the room it has at rest, so that none starts inside a collider
    near = table[:2] + table[plain:worn_]; near_of = lambda c: table[worn_:] if c.startswith("skirt") else near; low, high = S["guides"]["hit"]; hit = {a: round((lambda lo, hi: max(lo, min(hi, fit.room(bones[b][1], near_of(c)))))(*(S["skirt"]["hit"] if c.startswith("skirt") else (low, high))), 4) for c in chains for a, b in zip(chains[c], chains[c][1:] + chains[c][-1:])}; print("HIT least", {c: min(hit[b] for b in chains[c]) for c in chains})
springs = [{"name": c, **({"center": node[S["skirt"]["centre"]]} if c.startswith("skirt") and S["skirt"].get("centre") else {}), "colliderGroups": [2] if c.startswith("skirt") else [1] if tuned else [0], "joints": [{"node": node[b], "hitRadius": 0.008, "stiffness": 1.1 if c == "loop" else 0.7, "gravityPower": 0 if c == "loop" else 0.12, "gravityDir": [0, -1, 0], "dragForce": 0.45, **({"hitRadius": hit[b], **swing(b, names)} if tuned else {})} for b in names]} for c, names in chains.items()]
g["extensionsUsed"] = sorted((set(g.get("extensionsUsed", [])) - {"KHR_materials_specular"}) | {"VRMC_vrm", "VRMC_springBone", "VRMC_materials_mtoon"})
LOOKS = ("lookLeft", "lookRight", "lookUp", "lookDown"); gaze = {}
if all(n in expressions for n in LOOKS):   # the eyes can turn: tell a player from where they look and at how many degrees they have gone all the way
    whites = [o.matrix_world @ o.data.vertices[i].co for o in [bpy.data.objects["Face"]] for f in o.data.polygons if o.material_slots[f.material_index].name.startswith("eye_white") for i in f.vertices]; side, up, down = S.get("gaze", [40, 30, 30]); far = lambda d: {"inputMaxValue": d, "outputScale": 1.0}
    gaze = {"lookAt": {"type": "expression", "offsetFromHeadBone": gl(Vector((0, sum(v.y for v in whites) / len(whites), sum(v.z for v in whites) / len(whites))) - bones["head"][1]), "rangeMapHorizontalInner": far(side), "rangeMapHorizontalOuter": far(side), "rangeMapVerticalUp": far(up), "rangeMapVerticalDown": far(down)}}
    for n in S.get("shut", ["blink"]): expressions[n].update({"overrideLookAt": "blend"} if n == "blink" else {"overrideLookAt": "blend", "overrideBlink": "blend"})   # closed eyes neither turn nor close again
if lacking := [n for n in PRESET[:11] if n not in expressions]: print("LACKING expressions that every player asks for:", *lacking)
g.setdefault("extensions", {}).update({
    "VRMC_vrm": {"specVersion": "1.0", **gaze, "meta": {"name": S["name"], "authors": S["authors"], "licenseUrl": "https://vrm.dev/licenses/1.0/", "avatarPermission": "everyone"},
                 "humanoid": {"humanBones": {b: {"node": node[b]} for b in humanoid}}, "expressions": {"preset": {e: x for e, x in expressions.items() if e in PRESET}, **({"custom": own} if (own := {e: x for e, x in expressions.items() if e not in PRESET}) else {})}},
    "VRMC_springBone": {"specVersion": "1.0", "colliders": colliders, "colliderGroups": [{"name": "body", "colliders": list(range(plain))}, {"name": "clothed", "colliders": [0, 1] + list(range(plain, worn_))}, {"name": "legs", "colliders": list(range(worn_, len(colliders)))}], "springs": springs}})
j = json.dumps(g, ensure_ascii=False).encode(); j += b" " * (-len(j) % 4)
size = 12 + 8 + len(j) + 8 + len(rest)
open(out, "wb").write(struct.pack("<III", 0x46546C67, 2, size) + struct.pack("<II", len(j), 0x4E4F534A) + j + struct.pack("<II", len(rest), 0x004E4942) + rest)
print("REPORT", size // 1024, "KB", len(g["materials"]), "materials", len(humanoid), "humanoid bones", len(chains), "chains", targets)
