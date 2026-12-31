"""Locks of hair laid on the head: lock(), slim, from four points of a curve, a width and a height; wide_lock(), between two traced edges. numpy only; metres.
A point is (u, v, deep): two numbers that say where in a view it is seen, and how far under the hair's outer surface it lies, below 0 outside. The curve of a slim lock runs in these three, and only then is each of its points laid on the head, so it cannot leave the surface between them. Between the rows of points the faces are straight: more rows where the head bends sharply."""
import numpy as np
from kit import path, pointed


def curve(points, t):
    """A cubic Bezier curve: it runs from the first point to the last, the two between are handles that pull it."""
    a, b, c, d = np.asarray(points, float)
    t = np.asarray(t, float)[:, None]
    return (1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * b + 3 * t * t * (1 - t) * c + t ** 3 * d


def place(points, sight, inside, name="", samples=1251):
    """(u, v, deep) as places on the head. sight(u, v): from where to where one looks there, two rows of points; inside(x, y, z): how far under the surface a place lies, as for tool/field.py.
    A look that never gets so deep, as beside the outline, gives the deepest place on its way, and that is printed."""
    u, v, deep = np.asarray(points, float).T
    near, far = (np.asarray(p, float) for p in sight(u, v))
    way = near[:, None] + (far - near)[:, None] * np.linspace(0, 1, samples)[None, :, None]
    d = inside(*np.moveaxis(way, 2, 0)) - deep[:, None]
    met, row = (d > 0).any(1), np.arange(len(u))
    if not met.all():
        short = np.where(met, 0, -d.max(1))
        print(f"{name or 'a lock'}: {(~met).sum()} of {len(u)} points never get as deep as asked, the worst is number {short.argmax()} from the root, by {short.max() * 1000:.1f} mm")
    i = np.maximum(np.where(met, (d > 0).argmax(1), d.argmax(1)), 1)
    a, b = d[row, i - 1], d[row, i]
    k = np.where(met, np.clip(-a / np.where(b == a, 1, b - a), 0, 1), 1)[:, None]
    return way[row, i - 1] * (1 - k) + way[row, i] * k


def edge(points, sight, inside, name=""):
    """A traced edge for wide_lock(): (u, v, deep) as (x, y, z, deep). Pieces of one edge read in several views are put together with np.vstack."""
    return np.column_stack([place(points, sight, inside, name), np.asarray(points, float)[:, 2]])


def slope(P, inside, e=.0005): return np.stack([inside(*(P + d).T) - inside(*(P - d).T) for d in np.eye(3) * e], 1) / (2 * e)


def outward(P, inside):
    g = -slope(P, inside)
    return g / np.linalg.norm(g, axis=1, keepdims=True)


def nearest(P, skin):
    """The point of the skin (points, outward normals) next to each place, and the normal there."""
    i = np.concatenate([((c[:, None] - skin[0][None]) ** 2).sum(2).argmin(1) for c in np.array_split(P, len(P) // 200 + 1)])
    return skin[0][i], skin[1][i]


def room(P, F, skin):
    """The least that these faces stand off the skin, at their corners and in their middle; below 0 they lie inside."""
    V = np.vstack([P[sorted({i for f in F for i in f})]] + [P[np.array([f for f in F if len(f) == n])].mean(1) for n in sorted({len(f) for f in F})])
    at, U = nearest(V, skin)
    return ((V - at) * U).sum(1).min()


def lock(points, sight, inside, width, height, lift=0.0, rows=22, across=7, root=.006, skin=None, clear=.004, name=""):
    """Points and faces of a closed lock: outside a hill of that height, behind flat, its tip one point. The root sinks by root under the surface.
    lift: how far the whole lock is raised, so that neighbours do not cut through each other. across: an odd number.
    skin: (points, outward normals); where the lock comes nearer than clear it is raised along its own outward way. That leaves about clear, less where the skin slants against the lock (half of it at 40 degrees), and nothing is raised at the root, the first tenth. name: for what is printed."""
    t, q = np.linspace(0, 1, rows), np.linspace(-1, 1, across)
    soft = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    w = width / 2 * np.minimum(1, .72 + 1.1 * t) * (1 - t ** 3.4) ** .9
    h = height * (1 - t ** 2.2) ** .8 * (.25 + .75 * soft(t / .25))
    M = place(curve(points, t), sight, inside, name)
    D = np.gradient(M, axis=0)
    if (long := np.linalg.norm(D, axis=1, keepdims=True)).min() < 1e-6: raise ValueError(f"{name or 'a lock'}: its curve stands still at row {long.argmin()}: are two of its points the same?")
    D = D / long
    S = np.cross(D, outward(M, inside))
    if (long := np.linalg.norm(S, axis=1, keepdims=True)).min() < 1e-3: raise ValueError(f"{name or 'a lock'}: its curve runs straight into the head at row {long.argmin()}")
    S = S / long
    N = np.cross(S, D)
    M = M + N * (lift - root * np.clip(1 - t / .25, 0, 1) ** 1.5)[:, None]
    flat = M[:, None] + S[:, None] * (w[:, None] * q)[..., None]
    if skin is not None:
        V = flat.reshape(-1, 3)
        at, U = nearest(V, skin)
        out = np.maximum(clear - ((V - at) * U).sum(1), 0).reshape(rows, across).max(1) * np.clip((t - .1) / .15, 0, 1)
        for _ in range(6):      # spread along the lock, or it gets a bump
            e = np.pad(out, 1, "edge")
            out = np.maximum(out, (e[2:] + e[:-2]) / 2)
        flat = flat + N[:, None] * out[:, None, None]
    P = flat + N[:, None] * (h[:, None] * (1 - q * q) - .0002)[..., None]
    P[-1] = P[-1, across // 2]
    made = pointed(P, None, [tuple(range(across))[::-1]])      # the last side of each ring is the flat back
    return made.p, made.f


def wide_lock(left, right, inside, thick=.004, bulge=.0015, groove=.0015, rows=32, across=9, root=.006, skin=None, clear=.004, name=""):
    """Points and faces of a closed lock between two edges, rows of (x, y, z, deep) from the root to the tip they share. Neighbours share an edge until they part.
    bulge: how far the middle stands out; groove: how far the edges are drawn in, so that the seam between two locks shows. The rest as for lock(); over skin it gives about the room asked for in its middle, less at its edges and where the skin slants across it. When less than half of it is left below the root, that is printed."""
    name, left, right = name or "a lock", np.asarray(left, float), np.asarray(right, float)
    if not (np.isfinite(left).all() and np.isfinite(right).all()): raise ValueError(f"{name}: a point of its edges is no number")
    if (gap := abs(left[-1] - right[-1]).max()) > 1e-4: raise ValueError(f"{name}: its edges end {gap * 1000:.1f} mm apart, in place or in depth, and they have to share their tip")
    t, q = np.linspace(0, 1, rows), np.linspace(-1, 1, across)
    L, R = path(left, rows), path(right, rows)
    if np.linalg.norm((R - L)[0, :3]) < 1e-4: raise ValueError(f"{name}: its edges begin in one point")
    w = (q[None, :, None] + 1) / 2
    P = ((1 - w) * L[:, None] + w * R[:, None]).reshape(-1, 4)
    P, deep = P[:, :3], P[:, 3]
    for _ in range(8):      # down the surface's slope; by angle round the head it would pinch at the crown
        g = slope(P, inside)
        P = P - ((inside(*P.T) - deep) / np.maximum((g * g).sum(1), 1e-6))[:, None] * g
    N = outward(P, inside)
    if not np.isfinite(np.hstack([P, N])).all(): raise ValueError(f"{name}: at row {np.argwhere(~np.isfinite(np.hstack([P, N])))[0, 0] // across} of {rows} the surface has no slope: do its edges run through the head?")
    G = P.reshape(rows, across, 3)
    side = (np.cross(G[:-1, -1] - G[:-1, 0], np.gradient(G[:, across // 2], axis=0)[:-1]) * N.reshape(rows, across, 3)[:-1, across // 2]).sum(1)      # which way each row lies, seen from outside
    if (side * side[0]).min() <= 0: raise ValueError(f"{name}: its edges cross at row {(side * side[0] <= 0).argmax()} of {rows}")
    T, Q = np.repeat(t, across), np.tile(q, rows)
    end = np.clip((1 - T) / .2, 0, 1) ** .6
    up = (bulge * (1 - Q ** 2) - groove * np.clip((T - .2) / .3, 0, 1) * abs(Q) ** 5) * end - root * np.clip(1 - T / .18, 0, 1) ** 2
    low = up - thick * end - .0004
    if skin is not None:
        for _ in range(2):      # the evening takes room away again; once leaves slanted skin bare
            at, U = nearest(P, skin)
            out = (np.maximum(clear - ((P + N * low[:, None] - at) * U).sum(1), 0) / np.maximum((U * N).sum(1), .5) * np.clip((T - .1) / .15, 0, 1)).reshape(rows, across)
            for k in range(14):      # spread first, then evened, or it comes out faceted
                e = np.pad(out, 1, "edge")
                mean = (e[2:, 1:-1] + e[:-2, 1:-1] + e[1:-1, 2:] + e[1:-1, :-2]) / 4
                out = np.maximum(out, mean) if k < 6 else mean
            k = np.clip((t[:, None] - .7) / .25, 0, 1)
            P = P + N * (out * (1 - k) + out.max(1, keepdims=True) * k).reshape(-1, 1)      # at the tip all across give way alike
    top, under = ((P + N * h[:, None]).reshape(rows, across, 3) for h in (up, low))
    made = pointed(np.concatenate([top, under[:, ::-1]], 1), None, [tuple(range(2 * across))[::-1]])
    F = [f[::-1] for f in made.f] if side[0] < 0 else made.f
    if skin is not None:
        below = rows * 3 // 10 * 2 * across      # where the lift is whole
        kept = room(made.p, [f for f in F if min(f) >= below], skin)
        if kept < clear / 2: print(f"{name}: {kept * 1000:.1f} mm of room are left over the skin, asked were {clear * 1000:.1f}")
    return made.p, F
