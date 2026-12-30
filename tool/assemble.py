"""Parts of a character -> VRM 1.0. blender -b --factory-startup --python assemble.py -- parts.json out.vrm"""
import bpy, json, os, re, sys, tempfile
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import chains, moves, sheet, trim, vrm, weights

spec_path, out = sys.argv[sys.argv.index("--") + 1:]
S = json.load(open(spec_path)); here = os.path.dirname(os.path.abspath(spec_path)); print("TERMS", json.dumps(vrm.terms(S), ensure_ascii=False))
file_ = os.path.join(here, "out/hands.json"); fingers = json.load(open(file_)) if os.path.exists(file_) else {}   # where the hands put the finger joints

sources = [os.path.join(here, p) for p in ([S["source"]] if isinstance(S["source"], str) else S["source"])]   # one file for each part
extras = {m["name"]: m.get("extras", {}) for p in sources for m in vrm.read_glb(p)[0]["materials"]}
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
placed = {k: (p, (x, -z, y)) for k, (p, (x, y, z)) in S["bones"].items()} if "bones" in S else {**sheet.bones(sheet.measure(here)), **fingers}   # parts.json has y up and z forward, Blender z up and y back
bones = {k: (p, Vector(v)) for k, (p, v) in placed.items()}
for k, (p, v) in list(bones.items()):
    if k.startswith("left"): bones["right" + k[4:]] = (p.replace("left", "right"), Vector((-v.x, v.y, v.z)))
humanoid = list(bones); U = round(bones["head"][1].z / 1.335, 4)   # the lengths below were found on a figure whose head joint is that high
body = bpy.data.objects.get("Body"); face = lambda o: re.search(S["face"], o.name)
moves.fail([f'{o.name} has shapes, but "face" does not name it: they would be lost' for o in meshes if o.data.shape_keys and not face(o)])
hung = chains.Chains(S, here, meshes, bones); chains.old_hair(S, meshes, hung); own_ = [o.name for o in meshes if o.name in hung.weights or face(o) or re.search(moves.OWN, o.name)]
order = moves.sort(S, [o.name for o in meshes if o.name not in own_], own_, humanoid)
for i, e in enumerate(S.get("moves", [])):
    if pieces := [bpy.data.objects[n] for n, entry, _ in order if entry is e and "hang" in e]: hung.hang(e["hang"], pieces)
springs = hung.springs()

arm = bpy.data.objects.new("Armature", bpy.data.armatures.new("Armature")); bpy.context.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT")
for k, (p, v) in bones.items():
    b = arm.data.edit_bones.new(k); b.head = v; b.tail = v + Vector((0, 0, 0.03))   # all bones share the world's axes
for k, (p, v) in bones.items():
    if p: arm.data.edit_bones[k].parent = arm.data.edit_bones[p]
bpy.ops.object.mode_set(mode="OBJECT")
own, trunk, skin = weights.field(S, bones, U); have = {}
for name, entry, near in [*((n, {}, []) for n in own_), *order]:
    o = bpy.data.objects[name]; how = entry.get("with"); P = [v.co for v in o.data.vertices]
    if how == "skin" and not body: moves.fail([f"{name} moves with the skin, and there is no Body"])
    if near: have[name] = weights.like(o, [bpy.data.objects[n] for n in near], have); continue
    rows = skin(o, body) if how == "skin" else [trunk(p) for p in P] if how == "trunk" else [{how: 1.0}] * len(P) if how else [{entry["hang"]["from"] if entry else "head": 1.0}] * len(P) if name in hung.weights else [own(name)(p) for p in P]
    have[name] = [weights.mix(hung.weights[name](p), row) for p, row in zip(P, rows)] if name in hung.weights else rows
for o in meshes:
    o.vertex_groups.clear(); groups = {}
    for i, row in enumerate(have[o.name]):
        for b, w in row.items():
            if w > 1e-4: groups.setdefault(b, o.vertex_groups.get(b) or o.vertex_groups.new(name=b)).add([i], w, "REPLACE")

for e in S.get("under", []):   # skin that the maker says a garment always covers
    pick = lambda key: [o for o in meshes if re.search(e[key], o.name)]; skins, clothes = pick("skin"), pick("cloth")
    moves.fail([f'"under": no piece is named {e[k]}' for k, found in (("skin", skins), ("cloth", clothes)) if not found] + [f'"under": {o.name} belongs to the head or the hair, or is held: nothing is left out there' for o in skins if face(o) or re.search("^Hair|^ArtHair", o.name) or any("grip" in m and n == o.name for n, m, _ in order)] + [f'"under": {o.name} is both skin and cloth' for o in skins if o in clothes])
    trim.under(f"{e['skin']} under {e['cloth']}", skins, clothes, meshes, .06 * U, e.get("from", -1e9), e.get("to", 1e9), e.get("margin", .084))
release = S.get("release", {})
if "margin" in release: trim.mark(body, [bpy.data.objects[n] for n in own_ if re.search(moves.OWN, n)], [bpy.data.objects[n] for n, e, _ in order if e.get("with") == "skin" and "hang" not in e], .06 * U, release["margin"])

if "off" in release:
    names = [o.name for o in meshes]
    for k, o in enumerate(meshes): o.data.attributes.new("piece", "INT", "FACE").data.foreach_set("value", [k] * len(o.data.polygons)); trim.border(o)

# --- fewer meshes: the face with its shapes, the hair, the clothes. Only the shapes that an expression uses are kept.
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
held = []   # what a hand holds stays apart, with its origin at the grip
for e in [e for e in S.get("moves", []) if "grip" in e]:
    if group := [bpy.data.objects[n] for n, entry, _ in order if entry is e]:
        frame, place = vrm.grip(e, bones); o = join(e["grip"]["name"], group); o.parent = None; o.modifiers.clear(); o.vertex_groups.clear(); o.data.transform(frame.inverted()); held.append((e, place, o)); meshes = [m for m in meshes if m not in group]
joined = {"Face": [o for o in meshes if face(o)]}
joined["Hair"] = [o for o in meshes if is_hair(o)]
joined["Clothes"] = [o for o in meshes if o not in joined["Face"] and not is_hair(o)]
for name, group in joined.items():
    if group: join(name, group)
def export(**only):
    tmp = os.path.join(tempfile.mkdtemp(), "body.glb")
    bpy.ops.export_scene.gltf(**only, filepath=tmp, export_format="GLB", export_animations=False, export_morph=True, export_morph_normal=True, export_skins=True, export_all_influences=False, export_apply=False)
    return tmp
def write(out): vrm.write(export(), out, S, bones, humanoid, extras, shapes, *springs, [(e, place) for e, place, _ in held])
if S.get("under"): write(out[:-4] + "-whole.vrm"); trim.cut(bpy.data.objects["Clothes"], "under")
write(out)
for e, place, o in held: bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); vrm.thing(export(use_selection=True), f"{out[:-4]}-{o.name}", S, extras, e, place)
if "margin" in release: trim.cut(bpy.data.objects["Clothes"], "trim")
if "off" in release:
    for n in ("Clothes", "Hair", "Face"):
        if n in bpy.data.objects: trim.thin(bpy.data.objects[n], release["off"] * U / (2 if n == "Face" else 1), names, release.get("whole"))
for e, _, o in held:
    if release and not e.get("release", True): bpy.data.objects.remove(o)
if release: write(out[:-4] + "-release.vrm")
