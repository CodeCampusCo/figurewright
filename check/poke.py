"""How far the head reaches through the hair's core. blender -b --python poke.py -- head.glb hair.glb"""
import bpy, sys
from mathutils.bvhtree import BVHTree
bpy.ops.wm.read_factory_settings(use_empty=True)
for p in sys.argv[-2:]: bpy.ops.import_scene.gltf(filepath=p)
head, cap = bpy.data.objects["Head"], bpy.data.objects["HairCap"]; t = BVHTree.FromPolygons([v.co[:] for v in cap.data.vertices], [p.vertices[:] for p in cap.data.polygons])
c = head.data.vertices[0].co * 0; c.z = 1.46; out = []
for v in head.data.vertices:
    d = v.co - c; h = t.ray_cast(c, d.normalized())
    if h[0] and h[3] < d.length: out.append((d.length - h[3]) * 1000)
print("POKES", len(out), "points, deepest mm", round(max(out, default=0), 1))
