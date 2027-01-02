"""Parts of a character -> VRM 1.0. blender -b --factory-startup --python assemble.py -- parts.json out.vrm [outfit.json]; what the outfit names goes before the same key of parts.json"""
import bpy, json, os, re, sys, tempfile
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import chains, moves, press, sheet, trim, vrm, weights

spec_path, out, *outfit = sys.argv[sys.argv.index("--") + 1:]
S = {k: v for f in (spec_path, *outfit) for k, v in json.load(open(f)).items()}; here = os.path.dirname(os.path.abspath(spec_path)); print("TERMS", json.dumps(vrm.terms(S), ensure_ascii=False))
file_ = os.path.join(here, "out/hands.json"); fingers = json.load(open(file_)) if os.path.exists(file_) else {}   # where the hands put the finger joints

sources = [os.path.join(here, p) for p in ([S["source"]] if isinstance(S["source"], str) else S["source"])]   # one file for each part
extras = {}
for p in sources:
    extras.update({m["name"]: m["extras"] for m in vrm.read_glb(p)[0]["materials"] if m.get("extras")})   # the last part that says something of a material counts
bpy.ops.wm.read_factory_settings(use_empty=True)
for p in sources: bpy.ops.import_scene.gltf(filepath=p)
for m in [m for m in bpy.data.materials if m.name[-4:-3] == "." and m.name[:-4] in bpy.data.materials]: m.user_remap(bpy.data.materials[m.name[:-4]]); bpy.data.materials.remove(m)   # parts share their colours
for o in list(bpy.data.objects):
    if o.type != "MESH" or not re.search(S["keep"], o.name): bpy.data.objects.remove(o)
meshes = list(bpy.data.objects)
bpy.context.view_layer.update()
for o in meshes:   # bake the places in: weights and chains are worked out in the character's own space
    m = o.matrix_world.copy(); o.parent = None; o.matrix_world.identity(); o.data.transform(m)
for o in meshes:   # on a true plane the importer takes faces for flat shaded, and each would get points of its own: where nobody sees the normals, they become those of a ball as far behind the piece as it reaches
    if o.data.materials and all(m and vrm.unseen(S, m.name, extras.get(m.name, {})) for m in o.data.materials) and not all(f.use_smooth for f in o.data.polygons):
        P = [v.co for v in o.data.vertices]; mid = sum(P, Vector()) / len(P); back = mid - sum((f.normal * f.area for f in o.data.polygons), Vector()).normalized() * max((p - mid).length for p in P)
        o.data.shade_smooth(); o.data.normals_split_custom_set_from_vertices([(p - back).normalized() for p in P])

# --- where the bones go
placed = {k: (p, (x, -z, y)) for k, (p, (x, y, z)) in S["bones"].items()} if "bones" in S else {**sheet.bones(sheet.measure(here)), **fingers}   # parts.json has y up and z forward, Blender z up and y back
bones = {k: (p, Vector(v)) for k, (p, v) in placed.items()}
for k, (p, v) in list(bones.items()):
    if k.startswith("left"): bones["right" + k[4:]] = (p.replace("left", "right"), Vector((-v.x, v.y, v.z)))
humanoid = list(bones); U = round(bones["head"][1].z / 1.335, 4)   # the lengths below were found on a figure whose head joint is that high
fan = weights.fan(S, bones, U); turning = weights.rolls(bones, "elbow" in S or bool(fan)); moves.joints(bones, {k: v[:2] for k, v in turning.items()})   # after humanoid: a program that asks for the bones of a person must not get these
set_up = lambda made: moves.joints(bones, {k: (p, Vector(v)) for k, (p, v, _) in made.items()}) or made
helpers = {**set_up(fan), **set_up(moves.own_joints(S, bones, humanoid))}
ring = os.path.join(here, "out/neck-ring.json"); ring = json.load(open(ring))["rings"][0]["points"] if fan and os.path.exists(ring) else None   # where a head planned ring by ring ends
body = bpy.data.objects.get("Body"); face = lambda o: re.search(S["face"], o.name)
moves.fail([f'{o.name} has shapes, but "face" does not name it: they would be lost' for o in meshes if o.data.shape_keys and not face(o)])
hung = chains.Chains(S, here, meshes, bones); chains.old_hair(S, meshes, hung); own_ = [o.name for o in meshes if o.name in hung.weights or face(o) or re.search(moves.OWN, o.name)]
order = moves.sort(S, [o.name for o in meshes if o.name not in own_], own_, [*humanoid, *helpers])
for i, e in enumerate(S.get("moves", [])):
    if pieces := [bpy.data.objects[n] for n, entry, _ in order if entry is e and "hang" in e]: hung.hang(e["hang"], pieces)
for n, e, _ in order:
    if e.get("with") not in (None, "skin", "place", "trunk"): hung.there(e["with"], n)
springs = hung.springs(); turning.update(hung.turning); pressed = None
if deep := press.wanted(S):
    if not body: press.refuse("needs the skin, a piece called Body")
    if press.NAME in springs[1]: press.refuse(f'has colliders of its own called "{press.NAME}": give yours in "colliders" another name')
    pressed = press.Press(deep, S, bones, U, body, [o for o in meshes if re.search(moves.OWN, o.name)]); set_up(pressed.joints); springs = springs[0] + pressed.springs, {**springs[1], **pressed.pushers}

arm = bpy.data.objects.new("Armature", bpy.data.armatures.new("Armature")); bpy.context.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT")
for k, (p, v) in bones.items():
    b = arm.data.edit_bones.new(k); b.head = v; b.tail = v + Vector((0, 0, 0.03))   # all bones share the world's axes
for k, (p, v) in bones.items():
    if p: arm.data.edit_bones[k].parent = arm.data.edit_bones[p]
for k, turn in pressed.turned.items() if pressed else (): arm.data.edit_bones[k].matrix = Matrix.Translation(bones[k][1]) @ turn.to_4x4()
bpy.ops.object.mode_set(mode="OBJECT")
own, trunk, skin = weights.field(S, bones, U, ring, pressed); have = {}
stiff = weights.stiff({n: (e["with"], [v.co for v in bpy.data.objects[n].data.vertices]) for n, e, _ in order if e.get("with") in bones}, bones, U)
for name, entry, near in [*((n, {}, []) for n in own_), *order]:
    o = bpy.data.objects[name]; how = entry.get("with"); P = [v.co for v in o.data.vertices]
    if how == "skin" and not body: moves.fail([f"{name} moves with the skin, and there is no Body"])
    if "by" in entry: have[name] = [weights.spread(row, p, bones) for p, row in zip(P, weights.told(os.path.join(here, entry["by"]), name, P, bones))]; continue
    rows = weights.like(o, [bpy.data.objects[n] for n in near], have) if near else skin(o, body) if how == "skin" else [own("Body")(p) for p in P] if how == "place" else [trunk(p) for p in P] if how == "trunk" else [{stiff[name]: 1.0}] * len(P) if how else [{entry["hang"]["from"] if entry else "head": 1.0}] * len(P) if name in hung.weights else [own(name)(p) for p in P]
    if how == "skin": rows = hung.above(name, P, rows, trunk)
    if not near and how not in bones: rows = [weights.spread(row, p, bones) for p, row in zip(P, rows)]
    have[name] = [weights.mix(hung.weights[name](p), row) for p, row in zip(P, rows)] if name in hung.weights else rows
for o in meshes:
    o.vertex_groups.clear(); groups = {}
    for i, row in enumerate(have[o.name]):
        for b, w in row.items():
            if w > 1e-4: groups.setdefault(b, o.vertex_groups.get(b) or o.vertex_groups.new(name=b)).add([i], w, "REPLACE")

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
if rise := S.get("lift", 0):   # what stands on soles is made in the bare height, the soles below the floor: here the whole figure goes up onto them
    up = Vector((0, 0, rise)); arm.data.transform(Matrix.Translation(up)); [m.transform(Matrix.Translation(up), shape_keys=True) for m in {o.data for o in arm.children}]
    bones = {k: (p, v + up) for k, (p, v) in bones.items()}; springs = springs[0], {n: [(b, a + up, t and t + up, r) for b, a, t, r in L] for n, L in springs[1].items()}
def export(**only):
    tmp = os.path.join(tempfile.mkdtemp(), "body.glb")
    bpy.ops.export_scene.gltf(**only, filepath=tmp, export_format="GLB", export_animations=False, export_morph=True, export_morph_normal=True, export_skins=True, export_all_influences=False, export_apply=False)
    return tmp
def write(out):
    for o in arm.children: weights.four(o, turning)
    vrm.write(export(), out, S, bones, humanoid, extras, shapes, *springs, [(e, place) for e, place, _ in held], turning, {**helpers, **(pressed.joints if pressed else {})})
write(out)
for e, place, o in held: bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); vrm.thing(export(use_selection=True), f"{out[:-4]}-{o.name}", S, extras, e, place)
if "margin" in release: trim.cut(bpy.data.objects["Clothes"])
if "off" in release:
    for n in ("Clothes", "Hair", "Face"):
        if n in bpy.data.objects: trim.thin(bpy.data.objects[n], release["off"] * U / (2 if n == "Face" else 1), names, release.get("whole"), turning, helpers)
for e, _, o in held:
    if release and not e.get("release", True): bpy.data.objects.remove(o)
if release: write(out[:-4] + "-release.vrm")
