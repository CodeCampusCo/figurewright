"""Colliders that fill a clothed body up to its outermost surface. Metres on a figure whose head joint is 1.335 m high, Blender's axes (front is -y)."""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def tree(objects, keep, scale=1):
    V, F = [], []
    for o in objects:
        n = len(V); V += [v.co * scale for v in o.data.vertices]; F += [tuple(i + n for i in p.vertices) for p in o.data.polygons if keep(p.center)]
    return BVHTree.FromPolygons(V, F)

def seen(t, wide=.115, low=1.15, high=1.30, step=.006):
    """Points of the surface that show from the front, the back, the sides and above: what hair can lie on."""
    P = []; xs, zs, ys = np.arange(-wide, wide + 1e-6, step), np.arange(low, high, step), np.arange(-.13, .12, step)
    def ray(o, d):
        h = t.ray_cast(Vector(o), Vector(d))
        if h[0] and low < h[0].z < high and abs(h[0].x) < wide: P.append(h[0][:])
    for x in xs:
        for z in zs: ray((x, -.6, z), (0, 1, 0)); ray((x, .6, z), (0, -1, 0))
        for y in ys: ray((x, y, high), (0, 0, -1))
    return np.array(P)

def close(C, r, n=9000):
    """Pairs that lie near each other."""
    i, j = r.integers(0, len(C), n), r.integers(0, len(C), (n, 40)); return np.stack([i, j[np.arange(n), np.linalg.norm(C[j] - C[i][:, None], axis=2).argmin(1)]], 1)

def fill(P, inner, count=14, near=.0015, seed=1):
    """Spheres and capsules inside the points P, each as thick as fits, picked one by one for how much of P they reach. inner: the tree of all that is worn and the skin."""
    r = np.random.default_rng(seed); lo, hi = P.min(0), P.max(0); C = r.uniform(lo, hi, (9000, 3)); near_ = P[r.integers(0, len(P), 9000)] + r.normal(0, .012, (9000, 3)); C = np.vstack([C, near_]); C[:, 0] = abs(C[:, 0])   # half of them close under the surface
    ok = []
    for c in C:
        if all(inner.ray_cast(Vector(c), Vector(d))[0] for d in ((0, -1, 0), (0, 1, 0), (0, 0, -1), (1, 0, 0), (-1, 0, 0))): ok.append(c)   # shut in on every side but above: between neck and collar too
    C = np.array(ok); pairs = np.array([(C[i], C[j]) for i, j in np.vstack([r.integers(0, len(C), (6000, 2)), close(C, r)]) if .01 < np.linalg.norm(C[i] - C[j]) < .16] + [(c, c) for c in C[:1500]] + [(c, c * [-1, 1, 1]) for c in C[:2500]])
    A, D = pairs[:, 0], pairs[:, 1] - pairs[:, 0]; L = np.maximum((D ** 2).sum(1), 1e-12); half = P[P[:, 0] > -.004]; dist = []
    for a, d, l in zip(A, D, L):
        s = np.clip(((P - a) @ d) / l, 0, 1); dist.append(np.linalg.norm(P - a - s[:, None] * d, axis=1))
    dist = np.array(dist); R = dist.min(1); good = R > .004; dist, R, pairs = dist[good], R[good], pairs[good]
    M = P * [-1, 1, 1]; both = np.array([np.minimum(d, np.linalg.norm(M - a - np.clip(((M - a) @ (b - a)) / max(((b - a) ** 2).sum(), 1e-12), 0, 1)[:, None] * (b - a), axis=1)) for d, (a, b) in zip(dist, pairs)])   # with its mirror image
    gap = both - R[:, None]; left = np.full(len(P), .05); out = []
    for _ in range(count):
        gain = (left[None] - np.minimum(left[None], np.maximum(gap, near))).sum(1); k = int(gain.argmax())
        if gain[k] < .01: break
        left = np.minimum(left, gap[k]); a, b = pairs[k]; mirror = abs(a[0] + b[0]) < 1e-6 and abs(a[1] - b[1]) < 1e-6; same = np.allclose(a, b)
        out.append((a, None if same else b, R[k]));
        if not mirror and abs(a[0]) + abs(b[0]) > .004: out.append((a * [-1, 1, 1], None if same else b * [-1, 1, 1], R[k]))
    print("FIT", len(out), "colliders over", len(P), "points; surface left bare, mm: half", round(1000 * np.median(left), 1), "95%", round(1000 * np.quantile(left, .95), 1), "most", round(1000 * left.max(), 1))
    w = np.argsort(-left)[:200:12]; print("FITBARE", [(*P[i].round(3).tolist(), round(1000 * left[i])) for i in w]); return out

def room(p, colliders):
    """How far a point lies from the nearest of them (bone, a, b or None, radius)."""
    best = 1.0
    for _, a, b, r in colliders:
        d = b - a if b is not None else Vector((0, 0, 0)); k = max(0, min(1, (p - a).dot(d) / max(d.length_squared, 1e-12))); best = min(best, (p - a - d * k).length - r)
    return best
