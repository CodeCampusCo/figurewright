"""A line drawn on the nose, on the floor of a groove in the skin: seen from the front, hidden by the groove's walls once the head has turned so far that the nose's true outline stands there. Form alone, for any player.

    slot = Groove(P, T, skin, rows, tip)
    head = M.add("Head", lambda s: turned(slot.points(places(s)), slot.faces, slot.kinds(kinds)), sheet=True)
    slot.add(M, head, turned)

P, T: the skin at rest, y down, z back, triangles all wound one way. skin: the Surface it lies on. places(s): the same points in a state. kinds: for each triangle "skin", or "skin_fold" where it has no outline. turned(points, faces, material) makes a Piece in the kit's axes.
rows: from top to bottom the height, the line's middle, half its width, and the turn in degrees at which it shall be gone: a little after the true outline comes at that height. Half widths of 0 only at the two ends. tip: the height below which it is the nostril's darker mark.
Lengths are the drawing's pixels. The colours need "skin", "skin_fold", "line_nose" and "line_nostril"."""
import numpy as np
from kit import curve
try: import bpy
except ModuleNotFoundError: pass      # outside Blender all but add() can be used


STILL = .05      # of the drawing's pixels, chosen: what an expression may move the skin beside the groove


def cut(P, T, g, inside):
    """T with every edge that crosses g = 0 split there, where both its ends lie inside, alike for both faces at it. Returns the faces, for each the one it came from, and for each new point (a, b, share of b)."""
    v = g(P)
    v = np.where(np.abs(v) < 1e-6, 0, v)
    ok, new, at, faces, old = inside(P), [], {}, [], []

    def split(a, b):
        a, b = min(a, b), max(a, b)
        if v[a] * v[b] >= 0 or not (ok[a] and ok[b]): return None
        if (a, b) not in at:
            at[a, b] = len(P) + len(new)
            new.append((a, b, v[a] / (v[a] - v[b])))
        return at[a, b]

    for i, t in enumerate(T.tolist()):
        m = [split(t[k], t[(k + 1) % 3]) for k in range(3)]
        n = sum(x is not None for x in m)
        k = next((k for k in range(3) if (m[k] is None) == (n == 2)), 0)      # the one side that is split, or of two the one that is not
        a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
        p, q = m[(k + 1) % 3], m[(k + 2) % 3]
        got = [t] if n == 0 else [[a, m[k], c], [m[k], b, c]] if n == 1 else [[a, b, p], [a, p, q], [q, p, c]]
        faces += got
        old += [i] * len(got)
    return np.array(faces), np.array(old), new


def grow(P, new):
    """P, or what belongs to its points, with the new points of one cut."""
    if not new: return P
    a, b, t = (np.array(x) for x in zip(*new))
    return np.vstack([P, P[a] * (1 - t[:, None]) + P[b] * t[:, None]])


def sides(T): return np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])


class Groove:
    def __init__(self, P, T, skin, rows, tip, deep=6., snap=.3):
        """deep: how far under the skin the lid lies: below the deepest floor, but in a narrow nose not so far that it comes out at the other side. snap: points this close to the cut go onto it, along the skin, or it leaves needles that show as flecks."""
        y, middle, half, gone = np.array(rows, float).T
        self.skin, self.was, self.tip, self.deep = skin, (P, T), tip, deep
        self.top, self.end, self.middle, self.half, self.gone = y[0], y[-1], curve(y, middle), curve(y, half), curve(y, gone)
        if not ((gone > 0) & (gone < 90)).all(): raise ValueError("the turn at which the line is gone lies between 0 and 90 degrees")
        if half[0] or half[-1] or (half[1:-1] <= 0).any(): raise ValueError("half the line's width is 0 at its two ends, and only there")
        y = np.linspace(self.top, self.end, 200)      # between the rows too: width and turn may change at different heights
        if (2 * self.half(y) / np.tan(np.radians(self.gone(y)))).max() > deep - .5: raise ValueError("the groove's floor comes too near the lid: a greater deep, or a narrower line")
        wide = lambda q: np.where((q[:, 1] > self.top) & (q[:, 1] < self.end), self.half(q[:, 1]), 0)
        right, left = lambda q: q[:, 0] - self.middle(q[:, 1]) - wide(q), lambda q: self.middle(q[:, 1]) - wide(q) - q[:, 0]
        reach = np.abs(middle).max() + half.max() + 4

        def by(q, more=2.):
            """on the front of the nose, near the line"""
            k = (q[:, 1] > self.top - more) & (q[:, 1] < self.end + more) & (np.abs(q[:, 0]) < reach)
            k[k] = q[k, 2] < skin.on(q[k, 0], q[k, 1])[:, 2] + 4
            return k

        near = np.flatnonzero(by(P))
        a, b = right(P[near]), left(P[near])
        step = np.where(np.abs(a) < np.abs(b), -a, b)
        near, step = near[np.abs(step) < snap], step[np.abs(step) < snap]
        self.shift = np.zeros_like(P)
        self.shift[near, 0] = step
        self.shift[near, 2] = skin.on(P[near, 0] + step, P[near, 1])[:, 2] - skin.on(P[near, 0], P[near, 1])[:, 2]
        given, P, self.old, self.steps = T, P + self.shift, np.arange(len(T)), []
        for g in (right, left):
            T, old, new = cut(P, T, g, by)
            self.old = self.old[old]
            self.steps.append(new)
            P = grow(P, new)
        q = P[T].mean(1)
        inside = (np.maximum(right(P), left(P))[T].max(1) < .02) & by(q, 0) & (np.maximum(right(q), left(q)) < -.002)
        if not inside.any(): raise ValueError("no skin lies under the line: are its rows in the skin's axes?")
        kept = {tuple(x) for x in sides(T[~inside]).tolist()}
        self.rim = np.array([x for x in sides(T[inside]).tolist() if (x[1], x[0]) in kept])      # wound as the faces that were taken out
        self.out, self.P, self.T, self.old = np.unique(self.old[inside]), P, T[~inside], self.old[~inside]
        self.faces = [tuple(t) for t in self.T.tolist()]
        new = np.arange(len(P)) >= len(self.was[0])
        new[:len(self.shift)] |= self.shift.any(1)
        new[self.rim] = True
        self.beside = new[self.T].any(1)
        self.near = np.unique(given[np.union1d(self.out, self.old[self.beside])])

    def points(self, P):
        """The skin's places in any state, with those the cut has added. Walls, floor and lid stay as at rest, so no state may move the skin beside them."""
        far = np.linalg.norm(P[self.near] - self.was[0][self.near], axis=1).max()
        if far > STILL: raise ValueError(f"an expression moves the nose by {far:.2f} beside the groove, whose walls and line stay: keep the nose still there")
        P = P + self.shift
        for new in self.steps: P = grow(P, new)
        return P

    def kinds(self, kinds):
        """The material of each face that is left. No outline where the cut has moved or added a point or left an open edge: the normals bend there and make flecks, and the lid draws it instead."""
        self.lined = np.array(kinds) == "skin"
        return ["skin_fold" if b else kinds[i] for i, b in zip(self.old, self.beside)]

    def depth(self, y):
        """How deep the floor lies, on the character's right and left: both measured from the other side's edge, so that a slanting skin hides the line alike from both sides."""
        r, P, z = np.unique(self.rim), self.P, []
        for k in (-1, 1):
            s = r[(P[r, 0] - self.middle(P[r, 1])) * k > -.02]
            s = s[np.argsort(P[s, 1])]
            z.append(np.interp(y, P[s, 1], P[s, 2]))
        d = 2 * self.half(np.clip(y, self.top, self.end)) / np.tan(np.radians(self.gone(y)))
        return z[1] + d, z[0] + d

    def lid(self, n):
        """The skin that was taken out and that round it, sunk where nobody sees it: which points, where, and the faces. From the side it is this skin that draws the nose: with a line wider by deep its outline stands where it stood. n: the skin's normals."""
        P, T = self.was
        t = T[np.union1d(self.out, self.old[self.beside])]
        t = T[np.isin(T, t).any(1) & self.lined]
        r, at = np.unique(t, return_inverse=True)
        p = P[r] - n[r] * self.deep
        if (p[:, 2] < self.skin.on(p[:, 0], p[:, 1])[:, 2] + .5).any() or p[:, 2].max() > P[:, 2].max(): raise ValueError("the lid comes out of the nose: a smaller deep")
        return r, p, [tuple(f) for f in at.reshape(-1, 3).tolist()]

    def walls(self):
        """Which points of the cut skin, the places of the rim and of its foot, and the faces between."""
        r, at = np.unique(self.rim, return_inverse=True)
        p = self.P[r]
        a, b = self.depth(p[:, 1])
        foot = p.copy()
        foot[:, 2] = np.maximum(np.where(p[:, 0] < self.middle(p[:, 1]), a, b), p[:, 2])
        flat, n = foot[:, 2] - p[:, 2] < 1e-6, len(r)      # at the line's ends the floor meets the skin: there a wall has three corners, or is none
        return r, np.vstack([p, foot]), [(i, j) + (() if flat[j] else (j + n,)) + (() if flat[i] else (i + n,)) for i, j in at.reshape(-1, 2).tolist() if not (flat[i] and flat[j])]

    def line(self):
        """The line on the floor: places, faces, materials."""
        low, high = self.P[self.rim][..., 1].min(), self.P[self.rim][..., 1].max()
        y = np.sort(np.r_[np.linspace(low, high, 60), self.tip])
        s = np.array([-1.08, 1.08])      # a little wider than the groove, so that no gap shows beside it
        p = np.stack([self.middle(y)[:, None] + self.half(y)[:, None] * s, y[:, None] + 0 * s, np.column_stack(self.depth(y)) - .01], -1).reshape(-1, 3)
        return p, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(y) - 1)], ["line_nostril" if v >= self.tip else "line_nose" for v in y[:-1]]

    def add(self, M, head, turned):
        """Adds HeadLid, HeadGroove and ArtNose to the Model. head: the object made of points and faces."""
        P, T = self.was
        plain = bpy.data.meshes.new("plain")
        plain.from_pydata(P.tolist(), [], T.tolist())
        n = np.array([v.vector for v in plain.vertex_normals])      # the skin's before the cut, as the file weights them
        n *= -np.sign(n[np.argmin(P[:, 2]), 2])
        sunk = M.materials["skin_sunk"] = M.materials["skin"].copy()
        sunk.name = "skin_sunk"
        sunk["deep"] = float(np.linalg.norm(np.diff(M.world(turned(np.array([[0., 0, 0], [0, 0, self.deep]]), [], None).p), axis=0)))      # metres, added to its line when the parts are put together

        def lay(name, p, f, kind, n):      # wound as the skin is, whichever way it seems to look: sunk below the ridge the lid is inside out
            o = M.add(name, turned(p, f, kind), sheet=True)
            if (tuple(head.data.polygons[0].vertices) == self.faces[0]) != (tuple(o.data.polygons[0].vertices) == f[0]): o.data.flip_normals()
            o.data.normals_split_custom_set_from_vertices(n[:, [0, 2, 1]] * [1, 1, -1])

        r, p, f = self.lid(n)
        lay("HeadLid", p, f, "skin_sunk", n[r])
        for new in self.steps: n = grow(n, new)
        r, p, f = self.walls()
        n = n[r] / np.linalg.norm(n[r], axis=1, keepdims=True)
        lay("HeadGroove", p, f, "skin_fold", np.vstack([n, n]))      # with the skin's normals, or the light finds the walls
        M.add("ArtNose", turned(*self.line()))
