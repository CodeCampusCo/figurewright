"""Open edges per part, points at the same place counted as one. blender -b --python closed.py -- model.glb"""
import bpy, sys
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=sys.argv[-1]); yes, no = [], {}
for o in bpy.data.objects:
    if o.type != "MESH": continue
    key = [tuple(round(c * 1e5) for c in v.co) for v in o.data.vertices]; e = {}
    for p in o.data.polygons:
        q = [key[i] for i in p.vertices]
        for a, b in zip(q, q[1:] + q[:1]):
            if a != b: e[frozenset((a, b))] = e.get(frozenset((a, b)), 0) + 1
    k = sum(n == 1 for n in e.values())
    if k: no[o.name] = k
    else: yes.append(o.name)
print("CLOSED", len(yes), yes); print("OPEN", no)
print("TRIANGLES", sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == "MESH" for p in o.data.polygons))
