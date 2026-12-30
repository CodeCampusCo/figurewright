"""Fewer points in a dense mesh that has shapes (morphs), with every shape carried over. Runs in Blender."""
import bpy
import numpy as np
from mathutils.kdtree import KDTree


def thin(rest, triangles, keep, ratio, posed=None):
    """rest: the points (n x 3) as they lie at rest; triangles: their faces; keep: True for the points that must all stay; ratio: how much of the faces is left, about.
    posed: the same points in the shape in which none lie on each other. A mouth that is a slit when shut must be thinned open, else its two lips cannot be told apart.
    Returns the new points at rest, their faces, and for each new point the number of the old one it goes with: in any shape it lies at
        new + (shape[old] - rest[old])"""
    posed = rest if posed is None else posed
    mesh = bpy.data.meshes.new("thin"); mesh.from_pydata(posed.tolist(), [], triangles.tolist())
    o = bpy.data.objects.new("thin", mesh); bpy.context.collection.objects.link(o)
    free = o.vertex_groups.new(name="free"); free.add(np.flatnonzero(~keep).tolist(), 1, "REPLACE")
    m = o.modifiers.new("thin", "DECIMATE"); m.ratio, m.vertex_group, m.vertex_group_factor = ratio, "free", 10
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier="thin")
    points = np.array([v.co for v in o.data.vertices]); faces = [tuple(p.vertices) for p in o.data.polygons]
    bpy.data.objects.remove(o)
    tree = KDTree(len(posed))
    for i, p in enumerate(posed): tree.insert(p, i)
    tree.balance()
    found = [tree.find(p) for p in points]
    old = np.array([f[1] for f in found])
    print(f"THIN points {len(rest)} -> {len(points)}, {len(np.setdiff1d(np.flatnonzero(keep), old))} of {keep.sum()} to keep have none of their own; farthest from an old point {max(f[2] for f in found):.2g}")
    return points + rest[old] - posed[old], faces, old
