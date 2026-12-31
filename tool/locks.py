"""A slim lock of hair with a tip of its own: four points of a curve, a width and a height. numpy only; metres.
Each point is (u, v, deep): two numbers that say where in a view it is seen, and how far under the hair's outer surface it lies, below 0 outside. The curve runs in these three, and only then is each of its points laid on the head, so it cannot leave the surface between them. Between the rows of points its faces are straight: more rows where the head bends sharply."""
import numpy as np
from kit import pointed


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


def outward(P, inside, e=.0005):
    g = -np.stack([inside(*(P + d).T) - inside(*(P - d).T) for d in np.eye(3) * e], 1)
    return g / np.linalg.norm(g, axis=1, keepdims=True)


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
        near = np.concatenate([((c[:, None] - skin[0][None]) ** 2).sum(2).argmin(1) for c in np.array_split(V, len(V) // 200 + 1)])
        out = np.maximum(clear - ((V - skin[0][near]) * skin[1][near]).sum(1), 0).reshape(rows, across).max(1) * np.clip((t - .1) / .15, 0, 1)
        for _ in range(6):      # spread along the lock, or it gets a bump
            e = np.pad(out, 1, "edge")
            out = np.maximum(out, (e[2:] + e[:-2]) / 2)
        flat = flat + N[:, None] * out[:, None, None]
    P = flat + N[:, None] * (h[:, None] * (1 - q * q) - .0002)[..., None]
    P[-1] = P[-1, across // 2]
    made = pointed(P, None, [tuple(range(across))[::-1]])      # the last side of each ring is the flat back
    return made.p, made.f
