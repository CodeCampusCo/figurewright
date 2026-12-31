"""Do locks of hair end in one point and lie on the head? Made-up curves on an egg; needs numpy, no character.

    python3 check/locks.py

Looks at lock() and wide_lock() of tool/locks.py and at lock() and tress() of tool/kit.py. Prints FAULT and ends with 1 when a tip is not one point, an edge is open (at the root lock() may be), a face has no area, two faces beside each other are wound against each other, or when one of tool/locks.py leaves its curve or its edges, does not rise as it should, faces inwards, leaves less than LEAST of room over skin in its way, or takes what it has to refuse."""
import contextlib, io, os, sys
from collections import Counter
import numpy as np
sys.path[0] = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../tool")
import kit, locks

SIZE = np.array([.075, .115, .095])      # half the egg: across, up, forward; x to the left, y up, z forward
CURVE = [(.01, .1, 0), (.03, .06, 0), (.06, .02, 0), (.05, -.04, .008)]
WIDTH, HEIGHT, CLEAR = .02, .004, .004
NEAR = 2e-4      # metres, all four chosen: how far a row may lie off the curve,
BETWEEN = 1e-3      # and the straight faces between two rows,
BESIDE = .004      # a wide lock beside its edges, between two of its rows,
LEAST = .0015      # and what has to be left of CLEAR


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


def slim(lift=0.):
    n = 23      # odd, so that one row is the middle of the curve
    P, F = locks.lock(CURVE, sight, inside, WIDTH, HEIGHT, lift=lift, rows=n)
    yield from shape(P, F)
    if inwards(P, F): yield "it faces inwards"
    rows = P[:-1].reshape(n - 1, 7, 3)
    low = (rows[:, 0] + rows[:, -1]) / 2      # the middle of the flat back
    a, b, c, d = np.array(CURVE)
    for what, at, want in (("middle", low[n // 2], (a + 3 * b + 3 * c + d) / 8), ("tip", P[-1], d)):      # what is known of any such curve
        off = max(np.linalg.norm(at[:2] - want[:2]) if not lift else 0, abs(inside(*at) + lift - want[2]))
        if off > NEAR + .0002: yield f"its {what} lies {off * 1000:.2f} mm off the curve"
    t = (np.arange(8, n - 2) + .5) / (n - 1)      # half-way between two rows, below the root
    want = sum(k * p[2] for k, p in zip(((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3), CURVE))
    between = inside(*((low[8:-1] + low[9:]) / 2).T) + lift - want
    if abs(between).max() > BETWEEN: yield f"between its rows it leaves the head by {abs(between).max() * 1000:.2f} mm"
    high = np.linalg.norm(rows[:, 3] - low, axis=1).max()
    if abs(high - HEIGHT) > .1 * HEIGHT: yield f"it rises {high * 1000:.1f} mm, asked were {HEIGHT * 1000:.0f}"
    if inside(*low[0]) < .005: yield "the root does not sink in"


def room(P, skin):
    """Metres left between points of a finished lock and the skin."""
    return min(((p - skin[0]) * skin[1]).sum(1)[np.linalg.norm(skin[0] - p, axis=1).argmin()] for p in P)


def bump(slant):
    """Skin like a cheekbone, a ball of 4 cm that stands 3 mm out of the head under the middle of the curve; there it slants by so many degrees across the lock."""
    P = locks.place(np.array([(.053, .03, 0), (.055, .025, 0)]), sight, inside)
    along = np.diff(P, axis=0)[0] / np.linalg.norm(np.diff(P, axis=0))
    out = P[0] / SIZE ** 2
    out -= along * (out @ along)
    out /= np.linalg.norm(out)
    a = np.radians(slant)
    n = egg / np.linalg.norm(egg, axis=1, keepdims=True)
    return P[0] + .003 * out - .04 * (np.cos(a) * out + np.sin(a) * np.cross(along, out)) + .04 * n, n


def older(facing):
    way = [(0, 60, 0), (5, 62, 40), (8, 60, 90), (4, 55, 140)]
    made = kit.lock(way, 20, 6, "hair", facing=facing)
    yield from shape(made.p, made.f, 20)
    if np.linalg.norm(made.p[-1] - way[-1]) > 1e-6: yield "its tip is not where its line ends"


def refused(make, *how):
    try: make(*how)
    except ValueError: return
    yield "it was not refused"


def told():
    """A look that passes beside the head has to be reported."""
    with contextlib.redirect_stdout(io.StringIO()) as said: locks.place([(.0, .0, 0), (.08, .0, 0)], sight, inside)
    if "1 of 2 points" not in said.getvalue(): yield "it was not said"


def slim_at(points, skin=None): return locks.lock(points, sight, inside, WIDTH, HEIGHT, skin=skin)


def edges():
    """Two that share their tip; one point of the left one is read from the side, as in a second view."""
    side = lambda u, v: (np.column_stack([0 * u + .2, v, u]), np.column_stack([0 * u, v, u]))
    left = np.vstack([locks.edge([(.02, .1, 0), (.045, .07, 0)], sight, inside), locks.edge([(.05, .02, 0)], side, inside), locks.edge([(.05, -.04, .008)], sight, inside)])
    return left, np.vstack([locks.edge([(.0, .1, 0), (.02, .07, 0), (.03, .02, 0)], sight, inside), left[-1:]])


def wide(turned=False):
    both = edges()[::-1] if turned else edges()
    P, F = locks.wide_lock(*both, inside)
    yield from shape(P, F)
    if inwards(P, F): yield "it faces inwards"
    top = P[:-1].reshape(31, 18, 3)[:, :9]
    off = max(np.linalg.norm(top[:, k] - p[:3], axis=1).min() for e, k in zip(both, (0, 8)) for p in e[1:-1])
    if off > BESIDE: yield f"it passes {off * 1000:.1f} mm beside its edges"
    if np.linalg.norm(P[-1] - both[0][-1, :3]) > .001: yield "the tip is not where the edges meet"
    stands = -inside(*top[15].T)      # half-way down
    if stands[4] - max(stands[0], stands[8]) < .002: yield "the middle does not stand out over the edges"
    if inside(*top[0, 4]) < .004: yield "the root does not sink in"


a, b = np.meshgrid(np.linspace(-np.pi, np.pi, 241), np.linspace(-1.5, 1.5, 121))
egg = np.column_stack([(np.cos(b) * np.sin(a)).ravel(), np.sin(b).ravel(), (np.cos(b) * np.cos(a)).ravel()])
normal = egg / SIZE / np.linalg.norm(egg / SIZE, axis=1, keepdims=True)
mass = kit.tress([(-10, 60, 0), (-12, 62, 60), (-4, 60, 130)], [(10, 60, 0), (12, 62, 60), (-4, 60, 130)], "hair")
bad = False
for what, faults in (("a slim lock", slim()), ("a slim lock, raised", slim(lift=.001)), ("a look that passes beside the head", told()), ("a curve that stands still", refused(slim_at, [CURVE[0]] * 4)), ("a curve straight into the head", refused(slim_at, [(0, 0, k) for k in (0, .01, .02, .03)])), ("a wide lock", wide()), ("a wide lock, its edges the other way round", wide(True)), ("edges that do not meet", refused(locks.wide_lock, *(e[:k] for e, k in zip(edges(), (4, 3))), inside)), ("lock()", older(None)), ("lock(), facing one way", older((0, 1))), ("tress()", shape(mass.p, mass.f))):
    faults = list(faults)
    print("FAULT" if faults else "OK", what + "".join(": " + f for f in faults[:1]) + "".join(", " + f for f in faults[1:]))
    bad |= bool(faults)
places = lambda skin: (("a slim lock", slim_at(CURVE, skin)[0][6 * 7:]), ("a wide lock", locks.wide_lock(*edges(), inside, skin=skin)[0][10 * 18:]))      # below the root, where nothing is raised
for what, skin in (("the head itself", (egg * SIZE, normal)), *((f"a bump, slanted by {k} degrees", bump(k)) for k in (0, 20, 40, -40))):
    for lock, P in places(skin):
        left = room(P, skin)
        print("OK" if left > LEAST else "FAULT", f"{lock} over skin in its way, {what}: {left * 1000:.1f} mm of room, asked were {CLEAR * 1000:.0f}, at least {LEAST * 1000:.1f} have to be left")
        bad |= bool(left <= LEAST)
sys.exit(bad)
