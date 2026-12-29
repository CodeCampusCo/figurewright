"""Parts of a character -> VRM 1.0. blender -b --factory-startup --python assemble.py -- parts.json out.vrm"""
import bpy, json, os, re, sys, tempfile
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import chains, sheet, vrm, weights

spec_path, out = sys.argv[sys.argv.index("--") + 1:]
S = json.load(open(spec_path)); here = os.path.dirname(os.path.abspath(spec_path))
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
bones = {k: (p, Vector(v)) for k, (p, v) in (S.get("bones") or {**sheet.bones(sheet.measure(here)), **fingers}).items()}
for k, (p, v) in list(bones.items()):
    if k.startswith("left"): bones["right" + k[4:]] = (p.replace("left", "right"), Vector((-v.x, v.y, v.z)))
humanoid = list(bones); U = round(bones["head"][1].z / 1.335, 4)   # the lengths below were found on a figure whose head joint is that high
*swings, hung, skirt = chains.hang(S, here, meshes, bones)
by_name, worn_weight, neck_weight = weights.field(S, bones, U, skirt)

arm = bpy.data.objects.new("Armature", bpy.data.armatures.new("Armature")); bpy.context.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT")
for k, (p, v) in bones.items():
    b = arm.data.edit_bones.new(k); b.head = v; b.tail = v + Vector((0, 0, 0.03))   # all bones share the world's axes
for k, (p, v) in bones.items():
    if p: arm.data.edit_bones[k].parent = arm.data.edit_bones[p]
bpy.ops.object.mode_set(mode="OBJECT")
for o in meshes:   # where cloth covers the skin, the skin draws back a little, so that it cannot show in a bend
    if S.get("whole") and re.search(S["whole"], o.name):
        outward = [v.normal.copy() for v in o.data.vertices]
        for v, d in zip(o.data.vertices, outward): v.co -= d * .004 * U * weights.smooth((v.co.z - .56 * U) / (.08 * U)) * (1 - weights.smooth((v.co.z - 1.235 * U) / (.02 * U)) * (abs(v.co.x) < .09 * U))
skin_ = next((o for o in meshes if S.get("whole") and re.search(S["whole"], o.name)), None)
for o in meshes:
    f = hung.get(o.name) or by_name(o.name) or (neck_weight if o.name == "Neck" else (lambda p: {"head": 1.0}) if re.search(S["face"] + "|^Hair|^ArtHair", o.name) else (lambda p: {"chest": 1.0}))
    worn = worn_weight(o, skin_) if skin_ and S.get("wear") and re.search(S["wear"], o.name) else None
    o.vertex_groups.clear(); groups = {}
    for v in o.data.vertices:
        for b, w in (worn(v.index) if worn else f(v.co)).items():
            if w > 1e-4: groups.setdefault(b, o.vertex_groups.get(b) or o.vertex_groups.new(name=b)).add([v.index], w, "REPLACE")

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
joined = {"Face": [o for o in meshes if re.search(S["face"], o.name)]}
joined["Hair"] = [o for o in meshes if is_hair(o)]
joined["Clothes"] = [o for o in meshes if o not in joined["Face"] and not is_hair(o)]
for name, group in joined.items():
    if group: join(name, group)
tmp = os.path.join(tempfile.mkdtemp(), "body.glb")
bpy.ops.export_scene.gltf(filepath=tmp, export_format="GLB", export_animations=False, export_morph=True, export_morph_normal=True, export_skins=True, export_all_influences=False, export_apply=False)
vrm.write(tmp, out, S, bones, humanoid, extras, shapes, swings)
