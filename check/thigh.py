"""Does a thigh stay full, without a fold before the belly, when the hip bends? On a made-up body with its hips bent by a right angle.

    blender -b --factory-startup --python-exit-code 1 --python check/thigh.py

Looks at the skin, and at one tube of cloth round both thighs that moves with it. Prints how far the thigh dips before the belly, over its middle and at the worst place from its inner to its outer side, and the longest edge of the mesh there, 10 mm or less unbent.
For a skirt on the thighs ("hang" with "thighs" in parts.json) it says whether the cloth above its chains goes with the skin in front and the trunk behind.
It also puts the left leg in the poses of TURNS and counts the triangles in a patch of the outer hip that end up flat or turned over.
Ends with 1 when more turn over than TURNS allows, a dip is DIP or more, an edge EDGE or more, a share of a point lies outside 0 and 1, the shares of a point do not make one, or a point in the middle does not go with both legs alike.
With "groin" along the edge of the briefs the legs' share has to be nearly the same all along that edge and small in the crotch, and below it the inner side of a thigh has to be free of the other leg; without it all three have to be seen to fail. Further out it may dip up to DIP_EDGE.
With "groin": "soft" only the middle has to be full. Further out it folds, and there the dip has to be DIP or more: a control that the check still sees the line that shows there."""
import math, os, sys
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../tool"))
import chains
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
DIP_EDGE = 25      # mm, chosen: the same for the passage along the briefs' edge, which dips 18 towards the side; the fold of "soft" has 44
OVER = 60      # triangles that may turn over with the thigh straight ahead, where the belly hides the fold; chosen, the passage along the groin has 45
SOFT = 10      # the same for "soft" with the leg turned out; chosen, it has 2
EDGE_OF_BRIEFS = {"edge": [[0, .76, .75], [.02, .80, .765], [.06, .855, .80], [.11, .89, .85], [.15, .90, .90]], "over": [[.05, .09], [.13, .16], [.09, .16]]}      # on the made-up body
ALONG, CROTCH, OTHER = .3, .5, .05      # the legs' share: how much it may differ along that edge, the most in the crotch 2 cm above it, and the most of the other leg in the inner side of a thigh 4 cm below it. All chosen; along the edge it is .18, .35 and 0, without the setting .72, .70 and .14
ahead, aside, toes_out = (lambda d: Matrix.Rotation(math.radians(-d), 3, "X")), (lambda d: Matrix.Rotation(math.radians(-d), 3, "Y")), (lambda d: Matrix.Rotation(math.radians(d), 3, "Z"))
TURNS = (("straight ahead by 90 degrees", ahead(90), OVER, OVER), ("ahead by 45 and out to the side by 40", aside(40) @ ahead(45), 0, 0), ("turned out by 30 round its own axis, ahead by 60 and out to the side by 30", aside(30) @ ahead(60) @ toes_out(30), 0, SOFT))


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


def along_edge(shares):
    """How much the legs' share differs between points of the skin on the briefs' edge, how large it is in the crotch, 2 cm above the edge, and what the right leg has of it on the inner side of the left thigh, 4 cm below."""
    legs = lambda x, y, z: sum(w for b, w in shares(Vector((x, y, z))).items() if "Leg" in b or "Foot" in b)
    rows = np.array(EDGE_OF_BRIEFS["edge"]).T
    at = [(x, way * .1 * math.sqrt(1 - (x / .15) ** 2), np.interp(x, rows[0], rows[1 if way < 0 else 2])) for x in np.linspace(0, .15, 31) for way in (-1, 1)]
    there = [legs(*p) for p in at]
    inner = [shares(Vector((.008, y, z - .04))) for _, y, z in at[:2]]
    return max(there) - min(there), max(legs(0, y, z + .02) for x, y, z in at[:2]), max(sum(w for b, w in s.items() if b.startswith("right")) / sum(w for b, w in s.items() if "Leg" in b) for s in inner)


def turned_over(o, rows, turn):
    """How many triangles at the outside of the left hip end up flat or inside out when the left leg turns so: there cloth and skin come apart, and a dark mark shows."""
    P, h, M = np.array([v.co for v in o.data.vertices]), np.array(HIP), np.array(turn)
    s = np.array([sum(w for b, w in r.items() if b in ("leftUpperLeg", "leftLowerLeg", "leftFoot")) for r in rows])[:, None]
    Q, F = P * (1 - s) + (h + (P - h) @ M.T) * s, np.array([[p.vertices[k] for k in t] for p in o.data.polygons for t in ((0, 1, 2), (0, 2, 3))])
    C = P[F].mean(1)
    F = F[(C[:, 0] > .09) & (C[:, 2] > HIP.z - .06) & (C[:, 2] < HIP.z + .14)]
    across = lambda X: np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]])
    n, k = across(P), s[F].mean(1)
    e = n * (1 - k) + n @ M.T * k      # where each would face, bent without a fold
    return int(((across(Q) * e).sum(1) <= 1e-6 * (e * e).sum(1)).sum())


def band(body, cloth):
    """A skirt that hangs with "thighs" and goes with the skin: above its chains it follows the skin in front and the trunk behind, left and right alike."""
    own, trunk, _ = weights.field({}, BONES, 1)
    P = [v.co for v in cloth.data.vertices if .9 < v.co.z < .94]
    rows, turned = [own("Body")(p) for p in P], lambda w: {b.replace("left", "_").replace("right", "left").replace("_", "right"): s for b, s in w.items()}
    same = lambda a, b: all(abs(a.get(k, 0) - b.get(k, 0)) < 1e-6 for k in {*a, *b})
    def made(thighs, chains_=28):
        bones = dict(BONES); hung = chains.Chains({}, "", [cloth], bones)
        hung.hang({"name": "skirt", "from": "hips", "thighs": thighs, "chains": chains_, "joints": 3, "start": .87, "pushed_by": []}, [cloth])
        return hung.above(cloth.name, P, rows, trunk), [bones[f"skirt{i}_0"][0] for i in range(chains_)]
    mixed, n = made(101.5)[0], len(P) // ROUND
    part = lambda low, high: [i for i in range(len(P)) if low <= 360 / ROUND * min(i % ROUND, ROUND - i % ROUND) <= high]
    def goes(places, shares, other): return all(same(mixed[i], shares[i]) for i in places) and not all(same(shares[i], other[i]) for i in places)
    stiff = [trunk(p) for p in P]
    return [("goes with the skin in front", goes(part(0, 80), rows, stiff)),
            ("goes with the trunk behind", goes(part(125, 180), stiff, rows)),
            ("left as right", all(same(turned(mixed[i * ROUND + j]), mixed[i * ROUND + ROUND - j]) for i in range(n) for j in range(1, ROUND // 2))),
            ("all with the skin when every chain is on a thigh", all(map(same, made(180)[0], rows))),
            ("all with the trunk when none is", all(map(same, made(0)[0], stiff))),
            ("a chain at the limit and its mirror hang alike", made(30, 6)[1].count("hips") == 4)]


def main():
    body, cloth = tube("Body", 0, .5, 1.12), tube("LowerCloth", .008, .5, 1.04)
    bad = False
    for way, S in (("along the groin", {}), ("soft", {"groin": "soft"}), ("along the edge", {"groin": EDGE_OF_BRIEFS})):
        own, _, skin = weights.field(S, BONES, 1)
        of_skin = own("Body")
        for what, o, rows in (("skin", body, [of_skin(v.co) for v in body.data.vertices]), ("cloth", cloth, skin(cloth, body))):
            q = bent(o, rows)
            middle, across, edge, wrong = pit(q, o, HIP.x), [pit(q, o, x) for x in ACROSS], longest(q, o), []
            if None in (middle, *across): wrong.append(f"nothing to measure at {[round(x, 3) for x, v in zip((HIP.x, *ACROSS), (middle, *across)) if v is None]} m from the middle")
            else:
                if middle >= DIP: wrong.append("a dip over the middle")
                if way == "soft" and max(across) < DIP: wrong.append("the fold that this way leaves further out is not seen")
                if way != "soft" and max(across) >= (DIP_EDGE if S else DIP): wrong.append("a fold")
            if edge >= EDGE: wrong.append("a torn edge")
            if any(w < -1e-9 or w > 1 + 1e-9 for r in rows for w in r.values()): wrong.append("a share outside 0 and 1")
            if any(abs(sum(r.values()) - 1) > 1e-6 for r in rows): wrong.append("shares that do not make one")
            told = lambda v: "?" if v is None else f"{v:.0f}"
            print("WRONG" if wrong else "OK", f"{way}, {what}: dips {told(middle)} mm over the middle, {told(None if None in across else max(across))} at the worst place; longest edge {edge:.0f} mm", *([": " + ", ".join(wrong)] if wrong else []))
            bad |= bool(wrong)
            if o is not body: continue
            for how, turn, most, soft in TURNS:
                if way == "soft": most = soft
                n = turned_over(o, rows, turn)
                print("OK" if n <= most else "WRONG", f"{way}, the leg {how}: {n} triangles flat or turned over at the outer hip, {most} at most")
                bad |= n > most
        differs, crotch, other = along_edge(of_skin)
        held = differs < ALONG and crotch < CROTCH and other < OTHER if way == "along the edge" else differs > ALONG and crotch > CROTCH and other > OTHER
        print("OK" if held else "WRONG", f"{way}: the legs' share differs by {differs:.2f} along the briefs' edge and is {crotch:.2f} in the crotch, and the other leg has {other:.2f} of a thigh's inner side" + ("" if way == "along the edge" else ", which this has to see"))
        bad |= not held
        legs = [[sum(w for b, w in of_skin(Vector((0, y, z))).items() if b.startswith(side) and ("Leg" in b or "Foot" in b)) for side in ("left", "right")] for y in (-.1, 0, .1) for z in np.arange(.05, 1, .05)]
        alike = all(abs(a - b) < 1e-6 for a, b in legs) and max(map(sum, legs)) > .99
        print("OK" if alike else "WRONG", f"{way}: a point in the middle {'goes' if alike else 'does not go'} with both legs alike")
        bad |= not alike
    for text, good in band(body, cloth):
        print("OK" if good else "WRONG", f"a skirt above its chains: {text}")
        bad |= not good
    sys.exit(bad)


main()
