"""The skin that clothes cover for good, left out of the file that is given away."""
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

def mark(body, skins, clothes, far, margin):
    """Marks the faces of the body with clothes over each corner, no more than `far` above it, that nobody can look at through a collar, a cuff or a hem, with a `margin` round what can be seen: as far as the cloth slides. clothes: only what moves with the skin; what swings or is rigid uncovers it."""
    def tree(L):
        P, F = [], []
        for o in L: n = len(P); P += [v.co[:] for v in o.data.vertices]; F += [[n + i for i in p.vertices] for p in o.data.polygons]
        return BVHTree.FromPolygons(P, F)
    over, all_ = tree(clothes), tree([*clothes, *skins]); n = 2000; ways = [Vector((math.sqrt(1 - z * z) * math.cos(k * 2.39996), math.sqrt(1 - z * z) * math.sin(k * 2.39996), z)) for k in range(n) for z in [1 - (2 * k + 1) / n]]   # evenly over a sphere
    def covered(v):
        hit = over.ray_cast(v.co, v.normal, far)
        return hit[0] is not None and hit[1].dot(v.normal) < 0 and all(d.dot(v.normal) < .02 or all_.ray_cast(v.co + v.normal * 1e-4, d)[0] for d in ways)
    on = [covered(v) for v in body.data.vertices]; bare = [v.co for v, c in zip(body.data.vertices, on) if not c] + [v.co for o in skins if o is not body for v in o.data.vertices if not covered(v)]
    near = KDTree(len(bare)); [near.insert(p, i) for i, p in enumerate(bare)]; near.balance()
    deep = [c and (not bare or near.find(v.co)[2] > margin) for v, c in zip(body.data.vertices, on)]; gone = [all(deep[i] for i in p.vertices) for p in body.data.polygons]
    body.data.attributes.new("trim", "BOOLEAN", "FACE").data.foreach_set("value", gone); print("TRIM", sum(gone), "of", len(gone), "faces of the body, margin mm", round(1000 * margin, 1), "points that can be seen or lie bare", len(on) - sum(on), "of", len(on))

def cut(o):
    import bmesh
    b = bmesh.new(); b.from_mesh(o.data); k = b.faces.layers.bool["trim"]; bmesh.ops.delete(b, geom=[f for f in b.faces if f[k]], context="FACES"); b.to_mesh(o.data); b.free()
