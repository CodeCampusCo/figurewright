"""Does "lap" in an entry of "moves" let trousers span the pit under a bent hip, and change nothing else? On a made-up body with its hips bent by a right angle.

    blender -b --factory-startup --python-exit-code 1 --python check/lap.py [-- above over deep]

Prints OK lines and how deep the pit is; ends with 1 when something is wrong."""
import math, os, sys
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../tool"))
import moves, weights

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
    """How far the front dips below the top of the thigh, over the middle of a thigh and from the belly forwards."""
    P = points[[i for i, v in enumerate(o.data.vertices) if abs(v.co.x - HIP.x) < .006 and v.co.y < 0]]
    P = P[np.argsort([v.co.z for v in o.data.vertices if abs(v.co.x - HIP.x) < .006 and v.co.y < 0], kind="stable")]
    level = P[P[:, 1] < -.25][:, 2].max()
    line = np.concatenate([a + (b - a) * np.linspace(0, 1, 20)[:, None] for a, b in zip(P, P[1:]) if np.linalg.norm(b - a) < .1])
    top = [line[(line[:, 1] <= y) & (line[:, 1] > y - .005)][:, 2] for y in np.arange(-.1, -.25, -.005)]
    return max(level - min(t.max() for t in top if len(t)), 0)


def read(entry):
    """What the assembly gets for the trousers from this entry of "moves"."""
    return moves.sort({"moves": [{"parts": "^Lower", **entry}]}, ["LowerTrousers"], ["Body"], list(BONES))[0][1]


def main():
    bad = []
    def ok(what, good, more=""):
        print("OK" if good else "WRONG", what, more)
        if not good: bad.append(what)
    lap = [float(v) for v in sys.argv[sys.argv.index("--") + 1:]] if "--" in sys.argv else LAP
    body, trousers = tube("Body", 0, .5, 1.12), tube("LowerTrousers", .008, .5, 1.04)
    own, _, skin = weights.field({}, BONES, 1)
    plain, spanned = skin(trousers, body, read({"with": "skin"}).get("lap")), skin(trousers, body, read({"with": "skin", "lap": lap}).get("lap"))
    was, now = pit(bent(trousers, plain), trousers), pit(bent(trousers, spanned), trousers)
    ok("the pit is spanned", now < was / 2, f"{1000 * was:.0f} mm deep without, {1000 * now:.0f} mm with {lap}")
    ok("the seat moves as before", all(plain[i] == spanned[i] for i, v in enumerate(trousers.data.vertices) if v.co.y > .04))
    ok("each point's shares make one", all(abs(sum(w.values()) - 1) < 1e-6 for w in spanned))
    print("the skin's own pit:", round(1000 * pit(bent(body, [own("Body")(v.co) for v in body.data.vertices]), body)), "mm")
    for wrong in ({"with": "trunk", "lap": lap}, {"with": "skin", "lap": [.1, 0, .05]}, {"with": "skin", "lap": [.1, .1, 1e-9]}, {"with": "skin", "lap": .1}):
        try: said = f"taken: {read(wrong)}"
        except SystemExit as e: said = str(e)
        ok(f"{wrong} is refused for its lap", '"lap" is three numbers' in said, "" if '"lap" is three numbers' in said else said)
    sys.exit(bool(bad))


LAP = [.04, .16, .05]      # above, over, deep
main()
