"""Does a thigh stay full, without a fold before the belly, when the hip bends? On a made-up body with its hips bent by a right angle.

    blender -b --factory-startup --python-exit-code 1 --python check/thigh.py

Looks at the skin, and at one tube of cloth round both thighs that moves with it. Prints how far the thigh dips before the belly, over its middle and at the worst place from its inner to its outer side, and the longest edge of the mesh there, 10 mm or less unbent.
Ends with 1 when a dip is DIP or more, an edge EDGE or more, a share of a point lies outside 0 and 1, the shares of a point do not make one, or a point in the middle does not go with both legs alike.
With "groin": "soft" only the middle has to be full. Further out it folds, and there the dip has to be DIP or more: a control that the check still sees the line that shows there."""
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
ACROSS = (.04, .06, .08, .10, .12, .135)   # from the inner to the outer side of the thigh; the body is .15 wide to each side
ROUND = 96      # points in one ring of the made-up body
DIP, EDGE = 10, 40      # mm, both chosen


def tube(name, more, low, high):
    """Trunk and thighs in one, .3 wide and .2 deep, made larger by more."""
    a, z = np.linspace(0, 2 * math.pi, ROUND, endpoint=False), np.arange(low, high, .008)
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


def pit(points, o, x):
    """Along the mesh's own column of points nearest to x across the thigh: how far the front dips below the top of the thigh, from where the belly stands unbent forwards. None where a stretch has no point to measure."""
    first = min(range(ROUND), key=lambda i: abs(o.data.vertices[i].co.x - x) + (o.data.vertices[i].co.y > 0))
    P, front = points[first::ROUND], o.data.vertices[first].co.y
    line = np.concatenate([a + (b - a) * np.linspace(0, 1, 60)[:, None] for a, b in zip(P, P[1:])])
    top = [line[(line[:, 1] <= y) & (line[:, 1] > y - .005)][:, 2] for y in np.arange(front, -.25, -.005)]
    if not (P[:, 1] < -.25).any() or not all(len(t) for t in top): return None
    return 1000 * max(P[P[:, 1] < -.25][:, 2].max() - min(t.max() for t in top), 0)


def longest(points, o):
    """The longest of the mesh's own edges over the front of the thigh, bent."""
    rest = np.array([v.co for v in o.data.vertices])
    e = np.array([e.vertices[:] for e in o.data.edges])
    there = (abs(rest[:, 0]) > ACROSS[0] - .005) & (abs(rest[:, 0]) < ACROSS[-1] + .005) & (rest[:, 1] < 0)
    e = e[there[e].all(1)]
    return 1000 * np.linalg.norm(points[e[:, 0]] - points[e[:, 1]], axis=1).max()


def main():
    body, cloth = tube("Body", 0, .5, 1.12), tube("LowerCloth", .008, .5, 1.04)
    bad = False
    for way, S in (("along the groin", {}), ("soft", {"groin": "soft"})):
        own, _, skin = weights.field(S, BONES, 1)
        of_skin = own("Body")
        for what, o, rows in (("skin", body, [of_skin(v.co) for v in body.data.vertices]), ("cloth", cloth, skin(cloth, body))):
            q = bent(o, rows)
            middle, across, edge, wrong = pit(q, o, HIP.x), [pit(q, o, x) for x in ACROSS], longest(q, o), []
            if None in (middle, *across): wrong.append(f"nothing to measure at {[round(x, 3) for x, v in zip((HIP.x, *ACROSS), (middle, *across)) if v is None]} m from the middle")
            else:
                if middle >= DIP: wrong.append("a dip over the middle")
                if S and max(across) < DIP: wrong.append("the fold that this way leaves further out is not seen")
                if not S and max(across) >= DIP: wrong.append("a fold")
            if edge >= EDGE: wrong.append("a torn edge")
            if any(w < -1e-9 or w > 1 + 1e-9 for r in rows for w in r.values()): wrong.append("a share outside 0 and 1")
            if any(abs(sum(r.values()) - 1) > 1e-6 for r in rows): wrong.append("shares that do not make one")
            told = lambda v: "?" if v is None else f"{v:.0f}"
            print("WRONG" if wrong else "OK", f"{way}, {what}: dips {told(middle)} mm over the middle, {told(None if None in across else max(across))} at the worst place; longest edge {edge:.0f} mm", *([": " + ", ".join(wrong)] if wrong else []))
            bad |= bool(wrong)
        legs = [[sum(w for b, w in of_skin(Vector((0, y, z))).items() if b.startswith(side) and ("Leg" in b or "Foot" in b)) for side in ("left", "right")] for y in (-.1, 0, .1) for z in np.arange(.05, 1, .05)]
        alike = all(abs(a - b) < 1e-6 for a, b in legs) and max(map(sum, legs)) > .99
        print("OK" if alike else "WRONG", f"{way}: a point in the middle {'goes' if alike else 'does not go'} with both legs alike")
        bad |= not alike
    sys.exit(bad)


main()
