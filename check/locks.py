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


def room(P, F, first, skin):
    """Metres left between a finished lock and the skin, at its points and at the middles of its faces, from point number first on: above it is the root, where nothing is raised."""
    V = np.vstack([P[first:]] + [P[list(f)].mean(0)[None] for f in F if min(f) >= first])
    return min(((p - skin[0]) * skin[1]).sum(1)[np.linalg.norm(skin[0] - p, axis=1).argmin()] for p in V)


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


def beside(u, v): return np.column_stack([0 * u + .2, v, u]), np.column_stack([0 * u, v, u])      # looked at from the character's left: u is z, v is y


def edges():
    """Two that share their tip; one point of the left one is read from the side, as in a second view."""
    left = np.vstack([locks.edge([(.02, .1, 0), (.045, .07, 0)], sight, inside), locks.edge([(.05, .02, 0)], beside, inside), locks.edge([(.05, -.04, .008)], sight, inside)])
    return left, np.vstack([locks.edge([(.0, .1, 0), (.02, .07, 0), (.03, .02, 0)], sight, inside), left[-1:]])


def sweep():
    """From the parting round to behind the ear: read from the front first, then from the side; six points and four."""
    tip = locks.edge([(-.03, -.03, .004)], beside, inside)
    upper = np.vstack([locks.edge([(.005, .1, 0), (.03, .085, 0)], sight, inside), locks.edge([(.045, .06, 0), (.015, .035, 0), (-.012, .0, 0)], beside, inside), tip])
    return upper, np.vstack([locks.edge([(.005, .08, 0), (.045, .045, 0)], sight, inside), locks.edge([(.02, .0, 0)], beside, inside), tip])


def seam():
    """Two neighbours with the same rows down to the fork, and then each a first row of its own 1 cm on: how far apart the seam lies above it, metres."""
    left, right = edges()
    fork = locks.edge([(.03, .07, 0), (.04, .02, 0)], sight, inside)
    root = locks.edge([(.012, .1, 0)], sight, inside)
    a = locks.wide_lock(left, np.vstack([root, fork, locks.edge([(.042, .01, 0)], sight, inside), left[-1:]]), inside)[0]
    b = locks.wide_lock(np.vstack([root, fork, locks.edge([(.038, .01, 0), (.03, -.02, .004), (.02, -.045, .008)], sight, inside)]), np.vstack([right[:3], locks.edge([(.02, -.045, .008)], sight, inside)]), inside)[0]
    p, q = a[:-1].reshape(31, 18, 3)[:, 8], b[:-1].reshape(31, 18, 3)[:, 0]
    p = p[p[:, 1] > fork[-1, 1]]
    ab = np.diff(q, axis=0)
    t = np.clip(((p[:, None] - q[:-1]) * ab).sum(2) / (ab * ab).sum(1), 0, 1)
    return np.linalg.norm(q[:-1] + ab * t[..., None] - p[:, None], axis=2).min(1).max()


def wide(both):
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


def changed(row, column, value):
    """The two edges with one number of the left one changed."""
    left, right = edges()
    left[row, column] = value
    return left, right, inside


def less_room():
    """A lock that keeps too little room has to say so: skin that stands across it."""
    with contextlib.redirect_stdout(io.StringIO()) as said: P, F = locks.wide_lock(*edges(), inside, skin=bump(75), name="Sweep")
    left = room(P, F, 9 * 18, bump(75))
    if (left < CLEAR / 2) != ("Sweep" in said.getvalue()): yield f"{left * 1000:.1f} mm were left, and it said: {said.getvalue().strip() or 'nothing'}"
    if left >= CLEAR / 2: yield "the bump does not try it"


a, b = np.meshgrid(np.linspace(-np.pi, np.pi, 241), np.linspace(-1.5, 1.5, 121))
egg = np.column_stack([(np.cos(b) * np.sin(a)).ravel(), np.sin(b).ravel(), (np.cos(b) * np.cos(a)).ravel()])
normal = egg / SIZE / np.linalg.norm(egg / SIZE, axis=1, keepdims=True)
mass = kit.tress([(-10, 60, 0), (-12, 62, 60), (-4, 60, 130)], [(10, 60, 0), (12, 62, 60), (-4, 60, 130)], "hair")
bad = False
for what, faults in (("a slim lock", slim()), ("a slim lock, raised", slim(lift=.001)), ("a look that passes beside the head", told()), ("a curve that stands still", refused(slim_at, [CURVE[0]] * 4)), ("a curve straight into the head", refused(slim_at, [(0, 0, k) for k in (0, .01, .02, .03)])), ("a wide lock", wide(edges())), ("a wide lock, its edges the other way round", wide(edges()[::-1])), ("a wide lock swept round to the side", wide(sweep())), ("a wide lock without room", less_room()), ("edges that do not meet", refused(locks.wide_lock, *(e[:k] for e, k in zip(edges(), (4, 3))), inside)), ("a tip of two depths", refused(locks.wide_lock, *changed(-1, 3, .004))), ("edges that begin in one point", refused(locks.wide_lock, *changed(0, slice(None), edges()[1][0]))), ("edges that cross", refused(locks.wide_lock, *changed(2, slice(None), locks.edge([(.01, .02, 0)], sight, inside)[0]))), ("a point that is no number", refused(locks.wide_lock, *changed(1, 0, np.nan))), ("lock()", older(None)), ("lock(), facing one way", older((0, 1))), ("tress()", shape(mass.p, mass.f))):
    faults = list(faults)
    print("FAULT" if faults else "OK", what + "".join(": " + f for f in faults[:1]) + "".join(", " + f for f in faults[1:]))
    bad |= bool(faults)
places = lambda skin: (("a slim lock", *slim_at(CURVE, skin), 6 * 7), ("a wide lock", *locks.wide_lock(*edges(), inside, skin=skin), 9 * 18), ("a sweep", *locks.wide_lock(*sweep(), inside, skin=skin), 9 * 18))
for what, skin in (("the head itself", (egg * SIZE, normal)), *((f"a bump, slanted by {k} degrees", bump(k)) for k in (0, 20, 40, -40))):
    for lock, P, F, first in places(skin):
        left = room(P, F, first, skin)
        print("OK" if left > LEAST else "FAULT", f"{lock} over skin in its way, {what}: {left * 1000:.1f} mm of room, asked were {CLEAR * 1000:.0f}, at least {LEAST * 1000:.1f} have to be left")
        bad |= bool(left <= LEAST)
apart = seam()
print("OK" if apart < .0015 else "FAULT", f"the seam of two neighbours above their fork: {apart * 1000:.1f} mm apart, less than the groove's 1.5")
bad |= bool(apart >= .0015)
sys.exit(bad)
