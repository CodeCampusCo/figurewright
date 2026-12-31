"""Do locks of hair end in one point and lie on the head? Made-up curves on an egg; needs numpy, no character.

    python3 check/locks.py

Looks at lock() and wide_lock() of tool/locks.py and at lock() and tress() of tool/kit.py. Prints FAULT and ends with 1 when a tip is not one point, an edge is open (at the root lock() may be), a face has no area, two faces beside each other are wound against each other, or when one of tool/locks.py leaves its curve or its edges, comes nearer to the skin than asked or faces inwards, or the slim one does not rise as high as asked."""
import os, sys
from collections import Counter
import numpy as np
sys.path[0] = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../tool")
import kit, locks

SIZE = np.array([.075, .115, .095])      # half the egg: across, up, forward; x to the left, y up, z forward
CURVE = [(.01, .1, 0), (.03, .06, 0), (.06, .02, 0), (.05, -.04, .008)]
WIDTH, HEIGHT, CLEAR = .02, .004, .004
NEAR = 2e-4      # metres, chosen: how far the lock may lie off its curve


def inside(x, y, z):
    r = np.sqrt(sum((v / s) ** 2 for v, s in zip((x, y, z), SIZE)))
    return (1 - r) * r / np.maximum(np.sqrt(sum((v / s ** 2) ** 2 for v, s in zip((x, y, z), SIZE))), 1e-9)


def sight(u, v): return np.column_stack([u, v, 0 * u + .2]), np.column_stack([u, v, 0 * u])


def shape(P, F, root=0):
    """The faults of any lock. root: so many points, the first ones, are a ring that may be open."""
    P = np.asarray(P)
    ways = Counter((a, b) for f in F for a, b in zip(f, (*f[1:], f[0])))
    if max(ways.values()) > 1: yield "two faces beside each other are wound against each other"
    alone = [e for e in ways if e[::-1] not in ways and max(e) >= root]
    if alone: yield f"{len(alone)} open edges"
    if sum(np.linalg.norm(P - P[-1], axis=1) < 1e-6 * np.ptp(P, 0).max()) != 1: yield "the tip is not one point"
    area = [np.linalg.norm(sum(np.cross(P[f[i]] - P[f[0]], P[f[i + 1]] - P[f[0]]) for i in range(1, len(f) - 1))) for f in F]
    if min(area) < 1e-9 * np.ptp(P, 0).max() ** 2: yield "a face without area"


def inwards(P, F): return sum(np.dot(P[f[0]], np.cross(P[f[i]], P[f[i + 1]])) for f in F for i in range(1, len(f) - 1)) <= 0


def slim(skin=None, lift=0.):
    P, F = locks.lock(CURVE, sight, inside, WIDTH, HEIGHT, lift=lift, skin=skin)
    yield from shape(P, F)
    if inwards(P, F): yield "it faces inwards"
    if skin is None:
        t = np.linspace(0, 1, 22)
        want = locks.curve(CURVE, t)
        rows = P[:-1].reshape(21, 7, 3)
        low = (rows[:, 0] + rows[:, -1]) / 2      # the middle of the flat back
        late = t[:-1] > .3      # before that the root sinks
        off = np.linalg.norm(low[late, :2] - want[:-1][late, :2], axis=1).max() if not lift else 0
        deep = abs(inside(*low[late].T) + lift - want[:-1][late, 2]).max()
        if max(off, deep) > NEAR + .0002: yield f"it leaves its curve by {max(off, deep) * 1000:.2f} mm"
        high = np.linalg.norm(rows[:, 3] - low, axis=1).max()
        if abs(high - HEIGHT) > .1 * HEIGHT: yield f"it rises {high * 1000:.1f} mm, asked were {HEIGHT * 1000:.0f}"
        if np.linalg.norm(rows[0, 3] - rows[0, 0]) > WIDTH or inside(*low[0]) < .005: yield "the root does not sink in"
    else:
        near = min(((p - skin[0]) * skin[1]).sum(1)[np.linalg.norm(skin[0] - p, axis=1).argmin()] for p in P[7 * 7:])
        if near < CLEAR - .0005: yield f"it comes to {near * 1000:.1f} mm of the skin"


def wide(skin=None, turned=False):
    """Between two edges that share their tip; the one read further in on the egg's side, as in a second view."""
    side = lambda u, v: (np.column_stack([0 * u + .2, v, u]), np.column_stack([0 * u, v, u]))
    left = locks.edge([(.02, .1, 0), (.045, .07, 0), (.06, .02, 0), (.05, -.04, .008)], sight, inside)
    right = np.vstack([locks.edge([(.0, .1, 0), (.02, .07, 0), (.03, .02, 0)], sight, inside), left[-1:]])
    if skin is None: left = np.vstack([left[:2], locks.edge([(.05, .02, 0)], side, inside), left[-1:]])
    edges = (right, left) if turned else (left, right)
    P, F = locks.wide_lock(*edges, inside, skin=skin)
    yield from shape(P, F)
    if inwards(P, F): yield "it faces inwards"
    top = P[:-1].reshape(31, 18, 3)[:, :9]
    if skin is None:
        off = max(min(np.linalg.norm(top[:, k] - p[:3], axis=1)) for e, k in zip(edges, (0, 8)) for p in e[1:-1])
        if off > .006: yield f"it passes {off * 1000:.1f} mm beside its edges"
        if np.linalg.norm(P[-1] - left[-1, :3]) > .001: yield "the tip is not where the edges meet"
        stands = -inside(*top[15].T)      # half-way down
        if stands[4] - max(stands[0], stands[8]) < .002: yield "the middle does not stand out over the edges"
        if inside(*top[0, 4]) < .004: yield "the root does not sink in"
    else:
        low = P[:-1].reshape(31, 18, 3)[10:, 9:].reshape(-1, 3)
        at, U = locks.nearest(low, skin)
        if (near := ((low - at) * U).sum(1).min()) < CLEAR - .002: yield f"it comes to {near * 1000:.1f} mm of the skin"


a, b = np.meshgrid(np.linspace(-np.pi, np.pi, 241), np.linspace(-1.5, 1.5, 121))
egg = np.column_stack([(np.cos(b) * np.sin(a)).ravel(), np.sin(b).ravel(), (np.cos(b) * np.cos(a)).ravel()])
normal = egg / SIZE / np.linalg.norm(egg / SIZE, axis=1, keepdims=True)
old = kit.lock([(0, 60, 0), (5, 62, 40), (8, 60, 90), (4, 55, 140)], 20, 6, "hair")
mass = kit.tress([(-10, 60, 0), (-12, 62, 60), (-4, 60, 130)], [(10, 60, 0), (12, 62, 60), (-4, 60, 130)], "hair")
bad = False
for what, faults in (("a slim lock", slim()), ("a slim lock, raised", slim(lift=.001)), ("a slim lock over skin that is in its way", slim((egg * SIZE, normal))), ("a wide lock", wide()), ("a wide lock, its edges the other way round", wide(turned=True)), ("a wide lock over skin that is in its way", wide((egg * SIZE, normal))), ("the older lock()", shape(old.p, old.f, 20)), ("the older tress()", shape(mass.p, mass.f))):
    faults = list(faults)
    print("FAULT" if faults else "OK", what + "".join(": " + f for f in faults[:1]) + "".join(", " + f for f in faults[1:]))
    bad |= bool(faults)
sys.exit(bad)
