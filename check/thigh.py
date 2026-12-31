"""Does the front of the thigh stay full when a hip bends? On a made-up body with its hips bent by a right angle.

    blender -b --factory-startup --python-exit-code 1 --python check/thigh.py

Prints how far the thigh dips before the belly, on the skin and on trousers that move with it, and the longest edge there, 8 mm unbent. Ends with 1 when the dip is 10 mm or more, an edge 20 mm or more, or the shares of a point do not make one.
Both limits are choices: a passage as long in front as at the sides dips by 46 to 50, one all at one height tears the edges to 48 and more."""
import math, os, sys
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../tool"))
import weights

BONES = {"hips": ("", (0, 0, .95)), "spine": ("hips", (0, 0, 1.02)), "chest": ("spine", (0, 0, 1.12)), "neck": ("chest", (0, 0, 1.3)), "head": ("neck", (0, 0, 1.335))}
for side, x in (("left", 1), ("right", -1)):
    for above, *line in (("hips", ("UpperLeg", .08, .86), ("LowerLeg", .08, .45), ("Foot", .08, .08)), ("chest", ("UpperArm", .16, 1.27), ("LowerArm", .4, 1.27), ("Hand", .62, 1.27))):
        for name, far, up in line:
            BONES[side + name] = (above, (x * far, 0, up))
            above = side + name
BONES = {k: (p, Vector(v)) for k, (p, v) in BONES.items()}
HIP = BONES["leftUpperLeg"][1]


def tube(name, more, low, high):
    """Trunk and thighs in one, .3 wide and .2 deep, made larger by more."""
    a, z = np.linspace(0, 2 * math.pi, 96, endpoint=False), np.arange(low, high, .008)
    m = bpy.data.meshes.new(name)
    n = len(a)
    m.from_pydata([((.15 + more) * math.sin(k), -(.1 + more) * math.cos(k), h) for h in z for k in a], [], [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(z) - 1) for j in range(n)])
    return bpy.data.objects.new(name, m)


def bent(o, rows):
    """The points with both thighs straight ahead."""
    out = []
    for v, w in zip(o.data.vertices, rows):
        s, d = sum(x for b, x in w.items() if b.endswith("Leg") or b.endswith("Foot")), v.co - HIP
        out.append(v.co * (1 - s) + (HIP + Vector((d.x, d.z, -d.y))) * s)
    return np.array(out)


def pit(points, o):
    """Over the middle of a thigh: how far the front dips below the top of the thigh, from where the belly stands unbent forwards, and the longest edge there."""
    slice_ = sorted((i for i, v in enumerate(o.data.vertices) if abs(v.co.x - HIP.x) < .006 and v.co.y < 0), key=lambda i: o.data.vertices[i].co.z)
    P, front = points[slice_], min(o.data.vertices[i].co.y for i in slice_)
    level = P[P[:, 1] < -.25][:, 2].max()
    line = np.concatenate([a + (b - a) * np.linspace(0, 1, 60)[:, None] for a, b in zip(P, P[1:])])
    top = [line[(line[:, 1] <= y) & (line[:, 1] > y - .005)][:, 2].max() for y in np.arange(front, -.25, -.005)]   # a stretch without any point stops the check here
    return max(level - min(top), 0), np.linalg.norm(np.diff(P, axis=0), axis=1).max()


def main():
    body, trousers = tube("Body", 0, .5, 1.12), tube("LowerTrousers", .008, .5, 1.04)
    own, _, skin = weights.field({}, BONES, 1)
    bad = False
    for what, o, rows in (("skin", body, [own("Body")(v.co) for v in body.data.vertices]), ("trousers", trousers, skin(trousers, body))):
        deep, long = (1000 * v for v in pit(bent(o, rows), o))
        even = all(abs(sum(w.values()) - 1) < 1e-6 for w in rows)
        good = deep < 10 and long < 20 and even
        print("OK" if good else "WRONG", f"{what}: the thigh dips {deep:.0f} mm before the belly, longest edge {long:.0f} mm", "" if even else "and the shares of a point do not make one")
        bad |= not good
    sys.exit(bad)


main()
