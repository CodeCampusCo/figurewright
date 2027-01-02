"""Is a skin laid with tool/mesh.py closed, unfolded and alike on both sides, on a stout figure, a child and a man, also where thighs touch and an arm hangs by the trunk? Needs no character.

    python3 check/mesh.py

Three made-up figures of trunk, arm and leg, each from its own tables, laid by the kit alone: rings cast onto the form, joined at armhole and crotch, refined, mirrored, the edge of a colour cut in. Then small pieces that the kit has to take as they are, or refuse with the right words. Then the same is asked of faults planted here, which have to be found. OK or FAULT lines; ends with 1 when one is a FAULT."""
import os, sys
import numpy as np
sys.dont_write_bytecode = True
sys.path[0] = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../tool")      # in place of this folder, whose script has the same name
import mesh
from mesh import Mesh, cast, cut, onto, section, soft, table

HALF, STRIP, ROUND, SIDE = 14, 4, 12, 6      # edges of half the trunk, of the strip between the legs, round the arm, and of a chest row from the middle to the arm
OFF = .03      # how far a face's middle may lie off the form, in metres on a figure of 1.7 m: what large faces cut off in a hollow comes to .016 at most on the figures below
OVER = -.9      # cosine between two neighbours: below it, where the form bends by less than a right angle, one lies folded over onto the other. Where thighs touch the form itself turns back, and there it may
# tall: lengths in the script are for 1.7 m, and scaled. shoulder: outwards, up. hang: how far the arm is lowered, degrees. hole, long: where along the arm its first ring lies, and the wrist. neck: heights of its rings. trunk: height, half width, front, back. arm: along it from the shoulder, half its height, half its depth. leg: height, inner, outer, front, back
# The stout one's thighs touch, and its arm comes within 9 mm of the trunk. At 2 degrees lower faces fold over at the armpit, and this check says so: there the plan of the rings has to change, not the casting
FIGURES = {
    "stout": dict(tall=1.65, shoulder=(.165, 1.335), hang=50, hole=.1, long=.5, neck=(1.415, 1.43, 1.445),
        trunk=[(1.46, .058, -.05, .062), (1.41, .066, -.055, .065), (1.37, .13, -.08, .08), (1.32, .165, -.115, .095), (1.25, .178, -.15, .1), (1.15, .188, -.18, .1), (1.05, .2, -.205, .1), (.95, .205, -.195, .11), (.87, .19, -.16, .115), (.82, .14, -.11, .08), (.79, .05, -.06, .02)],
        arm=[(0, .052, .056), (.1, .054, .056), (.25, .046, .046), (.5, .03, .032)], leg=[(.92, .03, .19, -.13, .1), (.84, .003, .205, -.135, .12), (.76, 0, .2, -.13, .11), (.66, 0, .185, -.115, .095), (.56, .008, .168, -.095, .08), (.45, .02, .15, -.075, .065), (.34, .025, .15, -.06, .08), (.12, .05, .125, -.04, .045)]),
    "child": dict(tall=1.1, shoulder=(.095, .845), hang=0, hole=.02, long=.3, neck=(.887, .897, .907),
        trunk=[(.92, .03, -.026, .034), (.888, .033, -.028, .034), (.86, .07, -.04, .042), (.83, .092, -.056, .05), (.77, .094, -.07, .046), (.7, .092, -.08, .038), (.63, .096, -.085, .04), (.57, .098, -.078, .052), (.53, .085, -.066, .05), (.505, .055, -.045, .03), (.495, .02, -.025, .005)],
        arm=[(0, .03, .031), (.1, .0285, .029), (.16, .025, .025), (.3, .018, .019)], leg=[(.58, .02, .09, -.05, .04), (.52, .006, .1, -.066, .056), (.46, .005, .1, -.064, .05), (.38, .009, .092, -.054, .042), (.3, .014, .082, -.042, .034), (.22, .016, .082, -.034, .044), (.08, .028, .068, -.024, .026)]),
    "man": dict(tall=1.85, shoulder=(.175, 1.5), hang=0, hole=.03, long=.56, neck=(1.57, 1.585, 1.6),
        trunk=[(1.62, .055, -.045, .06), (1.575, .06, -.05, .06), (1.54, .12, -.065, .07), (1.49, .168, -.1, .085), (1.4, .172, -.13, .08), (1.3, .155, -.125, .065), (1.18, .14, -.115, .055), (1.06, .15, -.11, .07), (.98, .152, -.105, .08), (.93, .12, -.09, .06), (.905, .04, -.05, .01)],
        arm=[(0, .056, .06), (.1, .056, .058), (.22, .046, .045), (.3, .04, .04), (.36, .042, .042), (.56, .027, .03)], leg=[(1.04, .05, .14, -.1, .06), (.95, .014, .16, -.115, .085), (.88, .01, .16, -.115, .08), (.75, .018, .152, -.1, .065), (.6, .03, .135, -.07, .05), (.5, .036, .138, -.06, .065), (.38, .038, .145, -.05, .075), (.13, .06, .12, -.035, .045)])}


class Figure:
    """The form of the left half in parts, and the skin laid on it."""
    def __init__(s, tall, shoulder, hang, hole, long, neck, trunk, arm, leg):
        s.u, s.hole, s.long, s.neck = tall / 1.7, hole, long, neck; s.T, s.A, s.L = (table(r) for r in (trunk, arm, leg)); s.crotch, s.hip, s.ankle = min(trunk)[0], max(leg)[0], min(leg)[0]
        s.stocking = lambda p: s.crotch - .1 * s.u - .2 * p[:, 1] - p[:, 2]      # above 0 below its edge on the thighs
        a = np.radians(hang); s.at = np.array([shoulder[0], 0, shoulder[1]]); s.along = np.array([np.cos(a), 0, -np.sin(a)]); s.up = np.array([np.sin(a), 0, np.cos(a)])
    def trunk(s, p): w, f, b = (t(p[:, 2]) for t in s.T); c = (f + b) / 2; return np.maximum(section(p[:, 0], p[:, 1] - c, w, w, c - f, b - c, 2.2), s.crotch - p[:, 2])
    def arm(s, p): q = p - s.at; u = q @ s.along; h, d = (t(u) for t in s.A); return np.maximum(section(q[:, 1], q @ s.up, d, d, h, h, 2), -u)
    def leg(s, p): i, o, f, b = (t(p[:, 2]) for t in s.L); c, m = (i + o) / 2, (f + b) / 2; return np.maximum(section(p[:, 0] - c, p[:, 1] - m, c - i, o - c, m - f, b - m, 2), p[:, 2] - s.hip)
    def body(s, p): return soft(s.trunk(p), s.leg(p), .02 * s.u)
    def form(s, p): return soft(s.body(p), s.arm(p), .03 * s.u)
    def both(s, p): return np.minimum(s.form(p), s.form(p * [-1, 1, 1]))

    def lay(s, direct=()):
        """Gives the skin's points, its triangles, which of them are coloured, and the numbers of the left half's open ends. direct: limbs whose rings are cast at once onto the whole figure, both halves of it, and not first onto their own part."""
        M = Mesh(s.form); u = s.u; T, B = s.T[1], s.T[2]; round_ = np.linspace(0, np.pi, HALF + 1)
        ray = lambda part, c, d: cast(s.both, c, d, .5 * u) if part.__name__ in direct else onto(s.form, cast(part, c, d, .5 * u))
        def level(z, rise=0):
            q = ray(s.body, np.array([0, (T(z) + B(z)) / 2, z]), np.column_stack([np.sin(round_), -np.cos(round_), rise * np.sin(round_)])); q[[0, -1], 0] = 0; return q
        pit = s.at[2] - s.hole * np.sin(np.arccos(s.along[0])) - float(s.A[0](s.hole)) * s.up[2]; low = s.crotch + .035 * u; zs = np.linspace(pit - .045 * u, low, 12)
        rows = [M.add(level(z, .25 * max(0, k - 7) / 4)) for k, z in enumerate(zs)]
        for a, b in zip(rows, rows[1:]): M.strip(a, b)
        front, back = M.p[rows[-1][0]], M.p[rows[-1][-1]]; t = np.linspace(0, 1, STRIP + 1)[1:-1]; c = (front + back) / 2 + [0, 0, .01 * u]; d = back + (front - back) * t[:, None] - c; d[:, 2] = -.045 * u; strip = ray(s.body, c, d); strip[:, 0] = 0
        legs = [rows[-1] + M.add(strip)]; n = HALF + STRIP; a = np.radians(310 + 360 / n * np.arange(n))
        for z, rise in ((s.crotch - .01 * u, .3), (s.crotch - .045 * u, .15), *((z, 0) for z in np.linspace(s.crotch - .08 * u, s.ankle, 14))):
            i, o, f, b = (float(t(z)) for t in s.L); legs.append(M.add(ray(s.leg, np.array([(i + o) / 2, (f + b) / 2, z]), np.column_stack([np.sin(a) * (o - i) / (b - f), -np.cos(a), rise * np.sin(a)]))))
        for a, b in zip(legs, legs[1:]): M.strip(a, b, True)
        a = np.linspace(0, 2 * np.pi, ROUND, endpoint=False)
        ring = lambda x: ray(s.arm, s.at + s.along * x, np.outer(-np.cos(a), s.up) + np.outer(-np.sin(a), [0, 1, 0])); arms = [M.add(ring(x), pin=k == 0) for k, x in enumerate(np.r_[s.hole, s.hole + .018 * u, np.linspace(s.hole + .045 * u, s.long - .03 * u, 14)])]
        for p, q in zip(arms, arms[1:]): M.strip(p, q, True)
        b = np.linspace(0, 2 * np.pi, 16, endpoint=False); h, d = (float(t(s.long)) for t in s.A); hand = M.add(s.at + s.along * s.long + np.outer(-np.cos(b) * h, s.up) + np.outer(-np.sin(b) * d, [0, 1, 0]), pin=True); M.join(arms[-1], hand)
        hole = arms[0]; part = np.arange(SIDE)[:, None] / SIDE; chest = []
        for k, (zf, zb) in enumerate(zip(np.linspace(pit - .02 * u, s.at[2] + .012 * u, 5), np.linspace(pit - .015 * u, s.at[2] + .03 * u, 5))):
            f0, b0 = np.array([0, T(zf), zf]), np.array([0, B(zb), zb]); f1, b1 = M.p[hole[1 + k]], M.p[hole[-1 - k]]; f, b = f0 + (f1 - f0) * part, b1 + (b0 - b1) * (part + 1 / SIDE); f[:, 1] -= .03 * u * np.sin(np.pi * part[:, 0]); b[:, 1] += .012 * u * np.sin(np.pi * part[:, 0]); f, b = onto(s.form, f, 8), onto(s.form, b, 8); f[0, 0] = b[-1, 0] = 0
            chest.append((M.add(f) + [hole[1 + k]], [hole[-1 - k]] + M.add(b)))
        for (f0, b0), (f1, b1) in zip(chest, chest[1:]): M.strip(f1, f0); M.strip(b1, b0)
        M.strip(chest[0][0] + [hole[0]] + chest[0][1], rows[0]); last = chest[-1][0] + [hole[6]] + chest[-1][1]; free = []
        necks = [level(z) for z in s.neck]; start = np.array([M.p[i] for i in last])
        for t in (.3, .62): q = onto(s.form, start + (necks[0] - start) * t + [0, 0, .004 * u], 8); q[[0, -1], 0] = 0; q = M.add(q); free += q; M.strip(q, last); last = q
        for q in necks: q = M.add(q); M.strip(q, last); last = q
        M.relax([i for f, b in chest for i in f + b] + free + rows[0], 14); M.relax([i for r in (rows[-2], *legs[:3]) for i in r], 5)
        x, y, z = M.centres().T; M.refine(np.flatnonzero((y < T(z) / 2) & (x < s.at[0] * .8) & (z > pit - .15 * u) & (z < s.at[2]) | (x > s.at[0] * .6) & (np.abs(z - s.crotch - .05 * u) < .07 * u)))
        P, F = M.whole(); return *cut(P, F, s.stocking(P)), {"neck": last, "wrist": hand, "ankle": legs[-1]}


def measure(P, F, form):
    """For every triangle how far its middle lies off the form, and the cosine between its own way out and the form's. For every edge between two triangles the cosine between these and between the form's ways out at their middles, and the two. form: of the left half."""
    A, B, C = (P[F[:, k]] for k in range(3)); n = np.cross(B - A, C - A); n *= np.sign((A * n).sum()) / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-30); mid = (A + B + C) / 3; side = np.where(mid[:, :1] < 0, -1, 1) * [1, 0, 0] + [0, 1, 1]; out = mesh.slope(form, mid * side)[0] * side
    E = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); order = np.lexsort(E.T); E, of = E[order], np.tile(np.arange(len(F)), 3)[order]; k = np.flatnonzero((E[1:] == E[:-1]).all(1)); a, b = of[k], of[k + 1]
    return form(mid * side), (n * out).sum(1), (n[a] * n[b]).sum(1), (out[a] * out[b]).sum(1), np.stack([a, b], 1)


def fans(F):
    """The points whose faces do not all hang together by edges: two skins share them."""
    ring = {}
    for a, b, c in F.tolist():
        for p, q, r in ((a, b, c), (b, c, a), (c, a, b)): ring.setdefault(p, []).append({q, r})
    bad = []
    for p, links in ring.items():
        got = links.pop()
        while near := [k for k in links if k & got]: links = [k for k in links if not k & got]; got = got.union(*near)
        if links: bad.append(p)
    return bad


def faults(figure, P, F, colour, ends):
    """Yields what is wrong with a whole skin."""
    u = figure.u; mm = lambda v: f"{v / u * 1e3:.0f} mm"; at = lambda p: f"at {np.round(p, 3)}"; mid = P[F].mean(1); E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    one, n = np.unique(np.sort(E, 1), axis=0, return_counts=True); open_ = one[n == 1]; named = np.vstack([P[i] for i in ends.values()])
    loops = sum(len(i) - (k == "neck") for k, i in ends.items()) * 2; lost = [i for i in open_.ravel() if np.abs(named - np.r_[abs(P[i, 0]), P[i, 1:]]).max(1).min() > 1e-6]
    if len(open_) != loops or lost: yield f"{len(open_)} open edges, {loops} belong to neck, wrists and ankles" + (f", one {at(P[lost[0]])} does not" if lost else "")
    if (n > 2).any(): yield f"{(n > 2).sum()} edges with more than two faces, one {at(P[one[n > 2][0]].mean(0))}"
    way, n = np.unique(E, axis=0, return_counts=True)
    if (n > 1).any(): yield f"{(n > 1).sum()} edges whose two faces are wound against each other, one {at(P[way[n > 1][0]].mean(0))}"
    if bad := fans(F): yield f"{len(bad)} points shared by skins that only touch, one {at(P[bad[0]])}"
    off, turn, bend, due, pair = measure(P, F, figure.form)
    rim = [i for a, b in pair[colour[pair[:, 0]] != colour[pair[:, 1]]] for i in {*F[a]} & {*F[b]}]; stray = np.abs(figure.stocking(P[rim])) if rim else np.ones(1)
    if stray.max() > 1e-9: yield f"the colour's edge leaves its line by {mm(stray.max())} {at(P[rim[stray.argmax()]])}" if rim else "the colour has no edge"
    if (wrong := colour != (figure.stocking(mid) > 0)).any(): yield f"{wrong.sum()} faces have the wrong colour, one {at(mid[wrong][0])}"
    if abs(off[k := np.abs(off).argmax()]) > OFF * u: yield f"a face lies {mm(abs(off[k]))} off the form, {at(mid[k])}"
    if turn.min() <= 0: yield f"{(turn <= 0).sum()} faces look into the form, one {at(mid[turn.argmin()])}"
    if (over := (bend < OVER) & (due > 0)).any(): yield f"{over.sum()} faces lie folded over onto their neighbour, one {at(mid[pair[over][0, 0]])}"
    far, where, n = unlike(P, F, colour)
    if far > 1e-6 or n: yield f"the halves differ, by {mm(far)} {at(where)} and in {n} faces"


def unlike(P, F, colour):
    """How far the halves differ, where most, and in how many faces."""
    M = P * [-1, 1, 1]; twin, far = np.zeros(len(P), int), np.zeros(len(P))
    for i in range(0, len(P), 500): d = ((M[i:i + 500, None] - P) ** 2).sum(2); twin[i:i + 500] = d.argmin(1); far[i:i + 500] = np.sqrt(d.min(1))
    turned = lambda f: min((f[k], f[(k + 1) % 3], f[(k + 2) % 3]) for k in range(3)); here = {(turned(f), c) for f, c in zip(F.tolist(), colour)}; there = {(turned(f[::-1]), c) for f, c in zip(twin[F].tolist(), colour)}
    return far.max(), P[far.argmax()], len(here - there)


def pieces():
    """Yields each small case, and what is wrong with it. Most lie flat at height 0."""
    flat = lambda p: p[:, 2]; area = lambda P, F: np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])[:, 2] / 2
    def laid(points, *faces, off=10): M = Mesh(flat); M.add(np.c_[np.array(points, float) + [off, 0], np.zeros(len(points))]); M.f = list(faces); return M
    def snapped():
        P, F, _ = cut(*laid([(0, 0), (6, 4), (1, 1), (-1, 1)], (0, 1, 2), (0, 2, 3)).whole(), np.array([-1, 3, 0, 0] * 2, float)); a = area(P, F)
        if a.min() < .01: return f"a triangle of {a.min():.3f} is left"
    yield "a corner whose move would flatten the face beside it", snapped
    def concave(split):      # own: its corners, and the middle of the edge it shares with the one that is split
        M = laid([(0, 0), (1, 1), (2, 0), (1, 3), (-3, 1), (-2, 2)], (0, 1, 2, 3)); own = {*range(4)}
        if split: M.f.append((1, 0, 4, 5)); M.refine([1]); own |= {int(np.argmin([np.abs(p - [10.5, .5, 0]).sum() for p in M.p]))}
        P, F = M.whole(); a = area(P, np.array([f for f in F if {*f} <= own]))
        if (a <= 0).any() or abs(a.sum() - 2) > 1e-9: return f"its parts are {a.round(2)} large, and it is 2"
    yield "a concave face", lambda: concave(False)
    yield "a concave face beside one that is split", lambda: concave(True)
    def rim():
        M = Mesh(flat); a = np.radians(np.arange(6) * 60); ring = np.c_[1 - np.cos(a), np.sin(a), 0 * a]; ring[0] = 0; M.strip(M.add(ring), M.add(ring * [.8, 1, 1] + [.2, 0, 1]), True); P, F = M.whole()
        if len(P) != 24: return f"{24 - len(P)} points are shared"
    yield "an open rim that touches the middle in one point", rim
    def even(points, g, *faces):
        M = laid(points, *faces, off=0); far, _, n = unlike(*cut(*M.whole(), np.array([g[tuple(np.abs(p[:2]))] for p in M.whole()[0].tolist()], float)))
        if far > 1e-9 or n: return f"the halves differ by {far:.3f} and in {n} faces"
    yield "a corner equally near to the line on two edges", lambda: even([(1, 0), (0, 1), (2, 2), (0, -1)], {(1, 0): 1, (0, 1): -3, (2, 2): -3, (0, -1): 3}, (0, 2, 1), (0, 1, 3))
    yield "a cut face with two equal diagonals", lambda: even([(2, 2), (1, 0), (3, 0)], {(2, 2): 1, (1, 0): -1, (3, 0): -1}, (0, 1, 2))
    def shared():
        M = laid([(0, 0), (1, 0), (2, 0), (2, 1)]); M.strip([0, 1, 2], [0, 1, 3])
        if [len(f) for f in M.f] != [3]: return f"faces of {[len(f) for f in M.f]} corners"
        M.whole()
    yield "two rows that share an edge", shared
    def still(): M = laid([(0, 0), (1, 0), (1, 1)], (0, 1, 2)); M.pinned = {0, 1, 2}; M.relax([0, 1, 2], 2)
    yield "evening out where every point is pinned", still
    def unlaid(): M = laid([(0, 0), (1, 0), (1, 1)]); M.pinned = {0, 1, 2}; M.relax([0, 1, 2], 2)
    yield "evening out before any face is laid", unlaid
    def slid():
        M = Mesh(lambda p: np.linalg.norm(p - [.05, 0, 0], axis=1) - .1); ids = M.add([(0, -.05, .005 ** .5), (0, .05, .005 ** .5), (.005, 0, .0893)]); M.f = [tuple(ids)]
        try: M.relax(ids[2:], 1)
        except ValueError as e: return None if "beyond the middle" in str(e) else str(e)
        return f"a point is left {-M.p[2][0]:.4f} m beyond it"
    yield "a point that evening out takes over the middle", slid
    def rays():
        try: cast(lambda p: np.linalg.norm(p, axis=1) - 1, np.array([[2., 0, 0], [0, 0, 0], [0, 0, 0]]), [[1, 0, 0]] * 3, .5)
        except ValueError as e: return None if "1 of 3 rays begin outside" in str(e) and "2 of 3 rays find no way out" in str(e) else str(e)
        return "nothing is refused"
    yield "rays that begin outside, and others without a way out", rays


def planted():
    """Spoils a skin or the way it is laid, and yields each fault with whether it was found as what it is."""
    figure = Figure(**FIGURES["stout"]); P, F, colour, ends = figure.lay(); near = lambda p: int(np.abs(P - p).sum(1).argmin()); k = int(np.abs(P[F].mean(1) - [.1, -.19, 1.05]).sum(1).argmin())
    found = lambda word, P=P, F=F, colour=colour: any(word in f for f in faults(figure, P, F, colour, ends))
    def moved(*to): Q = P.copy(); [Q.__setitem__(i, p) for i, p in to]; return Q
    def refused(limb, word):
        try: figure.lay((limb,))
        except ValueError as e: return word in str(e)
    yield "an open edge", found("open edges", F=np.delete(F, k, 0), colour=np.delete(colour, k))
    a, b, c = F[k]; over = moved((a, P[a] + 2.2 * ((P[b] + P[c]) / 2 - P[a]))); yield "a face folded over onto its neighbour", found("folded over", over) and found("look into the form", over)
    G = F.copy(); G[k] = G[k][::-1]; yield "a face wound the other way", found("wound against", F=G)
    yield "a point of one half out of its place", found("halves differ", moved((a, P[a] + [0, 0, .002])))
    yield "a colour that runs over its edge", found("colour's edge", colour=colour ^ (np.arange(len(F)) == k))
    kept = Mesh.middle; Mesh.middle = lambda M: np.abs([p[0] for p in M.p]) < 1e-7
    try: yield "thighs that share all points where they touch", any("more than two" in f for f in faults(figure, *figure.lay()))
    finally: Mesh.middle = kept
    kept = globals()["cut"]; globals()["cut"] = lambda *a: (lambda P, F, inner: (P, F, ~inner))(*kept(*a))
    try: yield "a cut that takes outside for inside", any("wrong colour" in f for f in faults(figure, *figure.lay()))
    finally: globals()["cut"] = kept
    i, o, f, b = (float(t(.7)) for t in figure.L); c = np.array([(i + o) / 2, (f + b) / 2, .7]); inner = near([i + .001, c[1], .7]); twin = near(P[inner] * [-1, 1, 1]); far = cast(figure.both, c, [P[inner] - c], .5)[0]
    yield "thighs that share one point", found("only touch", F=np.where(F == twin, inner, F))
    yield "a ray that stops in the other thigh", far[0] < -.1 and found("off the form", moved((inner, far), (twin, far * [-1, 1, 1])))
    yield "thighs cast onto the whole figure: refused", refused("leg", "beyond the middle")
    yield "an arm cast onto the whole figure where it touches the trunk: refused", refused("arm", "no way out")


if __name__ == "__main__":
    bad = False
    for name, sizes in FIGURES.items():
        figure = Figure(**sizes); skin = figure.lay(); wrong = [*faults(figure, *skin)]; bad |= bool(wrong); print("FAULT" if wrong else "OK", f"{name}: {len(skin[1])} triangles, closed but for neck, wrists and ankles, unfolded, both halves the same", *wrong, sep="\n  " if wrong else " ")
    for what, ask in pieces():
        try: wrong = ask()
        except Exception as e: wrong = f"{type(e).__name__}: {e}"
        bad |= bool(wrong); print("FAULT" if wrong else "OK", what + (f": {wrong}" if wrong else ""))
    for what, found in planted(): bad |= not found; print("OK found:" if found else "FAULT not found:", what)
    sys.exit(bad)
