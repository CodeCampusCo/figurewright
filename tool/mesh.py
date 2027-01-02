"""A body's skin with edges that are planned first: a form that says what the figure looks like, and a mesh laid on it ring by ring and never rebuilt. It knows no figure; numpy only.
Places are metres in Blender's axes: x to the character's left, y to its back, z up. Only its left half is laid, the other one mirrors it.
A form is a function: an array of places -> for each about its distance to the surface, below 0 inside. Write one for each part (section() inside a function, its sizes from a table()) and put them together with soft().
A limb that touches its neighbour needs its own part of the form: cast() takes the first way out, and where two parts touch there is none between them. So write the left limb for itself, without abs(x), and lay it with onto(whole, cast(limb, ...)): first onto the limb alone, then out into the soft joins of the whole. A form that holds the left limbs only is enough for the half that is laid."""
import numpy as np
from kit import curve


def table(rows):
    """Rows of numbers, the first of each the height or the way along a limb: gives a smooth function of it for each other column."""
    r = np.array(sorted(rows), float); return [curve(r[:, 0], r[:, i]) for i in range(1, r.shape[1])]
def section(u, v, a0, a1, b0, b1, p):
    """An oval round (0, 0): reaches a0 and a1 along u (down and up), b0 and b1 along v. p: 2 an ellipse, more is squarer."""
    a, b = np.where(u < 0, a0, a1), np.where(v < 0, b0, b1)
    return (((np.abs(u) / a) ** p + (np.abs(v) / b) ** p) ** (1 / p) - 1) * np.sqrt(a * b)
def soft(a, b, k):
    """Two forms in one; where both surfaces are nearer than k the corner between them is filled."""
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k / 4
def slope(form, p, e=2e-4):
    """Which way is out, and how fast the form grows that way."""
    g = np.stack([form(p + e * np.eye(3)[k]) - form(p - e * np.eye(3)[k]) for k in range(3)], 1) / (2 * e); return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9), np.maximum(np.linalg.norm(g, axis=1), .2)
def onto(form, p, times=5):
    """The nearest place on the form, about; each time at most 1 cm further."""
    p = np.array(p, float)
    for _ in range(times): n, g = slope(form, p); p -= n * np.clip(form(p) / g, -.01, .01)[:, None]
    return p
def cast(form, centre, way, far):
    """Where rays from inside leave the form for the first time, no further off than far. Looked for in 239 steps: a gap narrower than one of them is not seen."""
    way = np.asarray(way, float); way = way / np.linalg.norm(way, axis=1, keepdims=True); c = np.broadcast_to(centre, way.shape); t = np.linspace(0, far, 240)
    v = form((c[:, None] + way[:, None] * t[:, None]).reshape(-1, 3)).reshape(len(way), -1) > 0
    if (bad := v[:, 0] | ~v.any(1)).any(): k = np.argmax(bad); raise ValueError(f"{bad.sum()} of {len(way)} rays " + (f"begin outside the form, the first at {c[k].round(4)}" if v[k, 0] else f"find no way out within {far} m, the first from {c[k].round(4)} towards {way[k].round(2)}: a neighbour that touches? Cast onto the limb's own part"))
    k = np.argmax(v[:, 1:], 1); a, b = t[k], t[k + 1]
    for _ in range(18): m = (a + b) / 2; out = form(c + way * m[:, None]) > 0; a, b = np.where(out, a, m), np.where(out, m, b)
    return c + way * a[:, None]


class Mesh:
    """The left half: p the points, f the faces (corners by number), pinned the points that relax() leaves alone."""
    def __init__(self, form): self.form, self.p, self.f, self.pinned = form, [], [], set()
    def add(self, points, pin=False):
        """Gives the numbers of the new points."""
        points = [np.array(q, float) for q in points]; n = len(self.p)
        if (least := min(q[0] for q in points)) < -1e-4: raise ValueError(f"a point lies {-least:.4f} m beyond the middle, on the other half: did a ray run into the limb over there?")
        self.p += points; ids = list(range(n, len(self.p)))
        if pin: self.pinned.update(ids)
        return ids
    def strip(self, a, b, closed=False):
        """Quads between two rows of as many points."""
        k = len(a) if closed else len(a) - 1; m = len(a); self.f += [tuple(dict.fromkeys((a[i], a[(i + 1) % m], b[(i + 1) % m], b[i]))) for i in range(k)]
    def join(self, a, b, closed=True):
        """Triangles between two rows of different numbers of points, by their share of the way."""
        m, n = len(a), len(b); ea, eb = (m, n) if closed else (m - 1, n - 1); i = j = 0
        while i < ea or j < eb:
            if j >= eb or i < ea and (i + .5) / ea < (j + .5) / eb: t = (a[i % m], a[(i + 1) % m], b[j % n]); i += 1
            else: t = (a[i % m], b[(j + 1) % n], b[j % n]); j += 1
            if len(set(t)) == 3: self.f.append(t)
    def middle(self):
        """The points that both halves share: in the middle and on the half's edge. A limb that touches the other one there keeps points of its own."""
        edges, n = np.unique(np.sort([(a, b) for f in self.f for a, b in zip(f, (*f[1:], f[0]))]), axis=0, return_counts=True); on = np.zeros(len(self.p), bool); on[edges[n == 1]] = True; return on & (np.abs([p[0] for p in self.p]) < 1e-7)
    def centres(self): return np.array([np.mean([self.p[i] for i in f], 0) for f in self.f])
    def relax(self, ids, times, hold=.5):
        """Evens out the spacing of the points that are free; they stay on the form, and those of the middle line in the middle."""
        P = np.array(self.p); E = {tuple(sorted((f[i], f[(i + 1) % len(f)]))) for f in self.f for i in range(len(f))}; near = {i: [] for i in ids}; middle = self.middle()
        for a, b in E:
            if a in near: near[a].append(b)
            if b in near: near[b].append(a)
        free = [i for i in ids if i not in self.pinned and len(near[i]) > 1]; mid = middle[free]
        for _ in range(times):
            q = np.array([P[near[i]].mean(0) if not m else np.mean([P[j] for j in near[i] if middle[j]], 0) for i, m in zip(free, mid)]); q = P[free] + hold * (q - P[free]); q = onto(self.form, q, 2); q[mid, 0] = 0; P[free] = q
        for i in free: self.p[i] = P[i]
    def refine(self, chosen):
        """Splits the chosen faces of four corners in four; a neighbour with a split edge is cut into triangles."""
        chosen = {k for k in chosen if len(self.f[k]) == 4}; cut = {}; middle = self.middle()
        for k in chosen:
            f = self.f[k]
            for i in range(4): cut.setdefault(tuple(sorted((f[i], f[(i + 1) % 4]))), None)
        if not cut: return
        keys = list(cut); new = onto(self.form, [(self.p[a] + self.p[b]) / 2 for a, b in keys]); new[[middle[a] and middle[b] for a, b in keys], 0] = 0; cut = dict(zip(keys, self.add(new))); faces = []
        inner = iter(onto(self.form, [np.mean([self.p[cut[tuple(sorted((f[i], f[(i + 1) % 4])))]] for i in range(4)], 0) for k, f in enumerate(self.f) if k in chosen]))
        for k, f in enumerate(self.f):
            e = [cut.get(tuple(sorted((f[i], f[(i + 1) % len(f)])))) for i in range(len(f))]
            if k in chosen: c = self.add([next(inner)])[0]; faces += [(f[i], e[i], c, e[i - 1]) for i in range(4)]
            elif not any(x is not None for x in e): faces.append(f)
            else:
                loop = [v for i in range(len(f)) for v in ((f[i], e[i]) if e[i] is not None else (f[i],))]; s = next(i for i, v in enumerate(loop) if v in e); loop = loop[s:] + loop[:s]
                faces += [(loop[0], loop[i], loop[i + 1]) for i in range(1, len(loop) - 1)]
        self.f = faces
    def whole(self):
        """Both halves in one skin: points and triangles, the left half's points first and under their own numbers. The faces are wound as the strips were laid; Model.add(closed=True) turns them outwards."""
        P = np.array(self.p); mid = self.middle(); P[mid, 0] = 0; twin = np.zeros(len(P), int); twin[mid] = np.flatnonzero(mid); twin[~mid] = len(P) + np.arange((~mid).sum()); Q = np.vstack([P, P[~mid] * [-1, 1, 1]])
        def halves(f):      # cut along the diagonal that lies nearer to the form, or the light shows steps
            if len(f) == 3: return [f]
            a, b = np.abs(self.form(np.array([P[f[0]] + P[f[2]], P[f[1]] + P[f[3]]]) / 2)); return [(f[0], f[1], f[2]), (f[0], f[2], f[3])] if a <= b else [(f[1], f[2], f[3]), (f[1], f[3], f[0])]
        F = [t for f in self.f for t in halves(f)]
        return Q, F + [tuple(int(twin[i]) for i in f[::-1]) for f in F]


def cut(P, F, g):
    """Cuts the edge of a colour into triangles: along g = 0, g a number for each point, above 0 inside. A corner nearer to the line than .28 of its edge is first moved onto it, or slivers come out. Gives points, triangles, which are inside."""
    P, g = P.copy(), g.copy(); E = np.unique(np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0); c = E[(g[E[:, 0]] > 0) != (g[E[:, 1]] > 0)]; best = {}
    for a, b in np.vstack([c, c[:, ::-1]]):
        t = g[a] / (g[a] - g[b])
        if t < .28 and t < best.get(a, (9,))[0] and (abs(P[a, 0]) > 1e-7 or abs(P[b, 0]) < 1e-7): best[a] = (t, P[a] + t * (P[b] - P[a]))
    for a, (_, q) in best.items(): P[a] = q; g[a] = 0
    new, points, faces, inner = {}, list(P), [], []
    def on(a, b):
        k = (min(a, b), max(a, b))
        if k not in new: t = g[a] / (g[a] - g[b]); new[k] = len(points); points.append(P[a] + t * (P[b] - P[a]))
        return new[k]
    for f in F.tolist():
        s = [np.sign(g[i]) for i in f]
        if min(s) >= 0 or max(s) <= 0: faces.append(f); inner.append(sum(s) > 0); continue
        if 0 in s: k = s.index(0); a, b, c = f[k], f[(k + 1) % 3], f[(k + 2) % 3]; m = on(b, c); faces += [[a, b, m], [a, m, c]]; inner += [g[b] > 0, g[c] > 0]; continue
        k = next(i for i in range(3) if s[i] != s[(i + 1) % 3] and s[i] != s[(i + 2) % 3]); a, b, c = f[k], f[(k + 1) % 3], f[(k + 2) % 3]; m, n = on(a, b), on(a, c)
        faces += [[a, m, n], *([[m, b, n], [n, b, c]] if np.linalg.norm(points[n] - points[b]) < np.linalg.norm(points[m] - points[c]) else [[m, b, c], [m, c, n]])]; inner += [g[a] > 0, g[b] > 0, g[b] > 0]
    return np.array(points), np.array(faces), np.array(inner, bool)
