"""A mouth cut into a head: a slit in its skin that opens to outlines taken from the drawings, with a hollow, tongue and teeth behind it. Every drawn mouth is the same points in other places, so each can be a shape (morph).
Units and axes as in draw.py and surface.py: x from the middle of the face, y down, z away from the viewer. numpy only."""
import numpy as np
import draw

N = 120      # points round the lips: number 0 is the corner at x > 0, then along the lower lip to the other corner, and back along the upper lip
ANGLE = np.arange(N) * 2 * np.pi / N
RINGS = np.r_[0, .05, .11, .18, .26, .35, .45, .56, .68, .8, .9, 1.]      # the skin round the slit, from the lips to where it keeps still, in even steps: uneven ones fold it
FADE = 1 - RINGS
HIDDEN = 5      # how far behind what the front view shows the skin taken out may lie: on one head sound cuts had up to 1.5, cuts that ran over the jaw's edge 19 and more


def ease(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def split(quads): return np.vstack([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])


def grid(rows, cols, wrap=False):
    return np.array([(i * cols + j, i * cols + (j + 1) % cols, (i + 1) * cols + (j + 1) % cols, (i + 1) * cols + j) for i in range(rows - 1) for j in range(cols if wrap else cols - 1)])


def sheet(kind, G, wrap=False): return kind, G.reshape(-1, 3), split(grid(*G.shape[:2], wrap))


def even(rows):
    """Directions round the lips, smoothed over a few points."""
    w = np.exp(-.5 * (np.arange(-3, 4) / 1.5) ** 2); w /= w.sum()
    return np.stack([np.convolve(np.r_[rows[-3:, i], rows[:, i], rows[:3, i]], w, "valid") for i in (0, 1)], 1)


class Slit:
    """rest: the closed mouth's parts; shapes[name]: the same parts in each drawn mouth. A part is (material, points, triangles); the first is the whole skin of the head, whose points from number base on belong to the mouth, N to a ring."""
    def __init__(self, points, quads, face, drawn, y, reach, cheek, nose, behind, jaw, inside=(("mouth_tongue", "tongue", 1.7), ("mouth_teeth", "teeth_up", 1.3), ("mouth_teeth", "teeth_low", 1.3)), open_line=(-.55, .35, .7, 1.05), closed_line=(.8, 1.05, 1.3), above=9., open_face=None):
        """All lengths are for a head about 150 units high from crown to chin, as in the drawings used so far; bring another scale to that first.
        points, quads: the head, all faces wound one way. face: its Surface seen from the front.
        drawn: name -> what the drawing shows of that mouth; "neutral" is the closed one. Each a dict with
            lips: 120 x 2 outline. Number 0 is the corner at x > 0, 1 to 59 the lower lip, 60 the corner at x < 0, 61 to 119 the upper lip. Along each lip x should run one way; where it turns back a little, near a corner, teeth and tongue take the widest place reached. Shut, both lips have the same places;
            open: True if it opens; deep: how far its corners go back, as a share of its height; chin: how far the chin goes down;
            line: strength of the lips' line at each point (left out: even when open, thinner towards the ends when shut);
            and the parts seen inside, as (x, top, bottom), rows of the same length over x >= 0, both sides alike. top None: from the upper lip down to bottom. bottom None: from top down to the lower lip.
        y: height of the closed lips. reach: how far beside, above and below it the skin gives way.
        cheek: x at which the pull of the corners ends. nose: (y, length) above which nothing is pulled back. behind: (z, length) over which the pull ends towards the ear; the hole for the mouth reaches to its middle at most.
        jaw: (y, length) over which the chin's way down sets in, (z, length) before which it ends towards the ear, (y, length) in which the throat takes it up.
        inside: (material, name in drawn, distance behind the lips). open_line, closed_line: edges of the lips' line from the lip outwards: dark, middle, pale. above: how far over and under the opening the pull reaches.
        open_face: the Surface that open mouths lie on, where the closed lips are modelled in the skin: the same face without them. Left out: face."""
        self.check(drawn, inside)
        self.face, self.drawn, self.y, self.reach, self.cheek, self.nose, self.behind, self.jaw = face, drawn, y, reach, cheek, nose, behind, jaw
        self.open_face = open_face
        self.inside, self.open_line, self.closed_line, self.above = inside, open_line, closed_line, above
        self.cut(points, quads)
        self.rest = self.shape(None)
        self.shapes = {k: self.shape(k) for k in drawn if k != "neutral"}

    @staticmethod
    def check(drawn, inside):
        for name, d in drawn.items():
            lips = np.asarray(d["lips"], float)
            if lips.shape != (N, 2): raise ValueError(f"{name}: lips must be {N} places (x, y)")
            lower, upper = lips[:N // 2 + 1], np.vstack([lips[N // 2:], lips[:1]])
            if lips[0, 0] <= 0 or lips[N // 2, 0] >= 0 or lower[:, 1].mean() < upper[:, 1].mean() - 1e-6: raise ValueError(f"{name}: lips must start at the corner at x > 0 and go along the lower lip first")
            for _, key, _ in inside:
                if d.get(key) is not None and d[key][1] is None and d[key][2] is None: raise ValueError(f"{name}: {key} needs a top or a bottom")

    def z(self, x, y, opened=0):
        """The face's depth; opened: how far it is the one of open mouths, 0 to 1."""
        z = self.face.centre[2] - self.face.near(x, y)
        if self.open_face is None or not np.any(opened): return z
        return z * (1 - opened) + (self.open_face.centre[2] - self.open_face.near(x, y)) * opened

    def cut(self, V, Q):
        """Takes the skin round the mouth out of the head and sews in rings of its own round the slit."""
        wide, up, down = self.reach
        beyond = "reach goes beyond the face: there is no skin to be seen from the front at its edge"
        if wide >= np.abs(V[:, 0]).max() or self.y - up <= V[:, 1].min() or self.y + down >= V[:, 1].max(): raise ValueError(beyond)
        tall = lambda y: np.where(y < self.y, up, down)
        share = lambda P: (P[:, 0] / wide) ** 2 + ((P[:, 1] - self.y) / tall(P[:, 1])) ** 2
        front = V[:, 2] < self.behind[0] + self.behind[1] / 2
        old = share(V)
        # of all that lies in the oval as seen from the front, only the patch that hangs together with the lips: the chin's underside may lie in it too
        within = np.flatnonzero(((old < 1.13) & front)[Q].any(1))
        middle = np.array([0, self.y, float(self.z(0, self.y))])
        reached = np.zeros(len(V), bool)
        reached[Q[within[np.argmin(np.linalg.norm(V[Q[within]].mean(1) - middle, axis=1))]]] = True
        while True:
            patch = within[reached[Q[within]].any(1)]
            if reached[Q[patch]].all(): break
            reached[Q[patch]] = True
        out = V[np.unique(Q[patch])]
        if np.nanmax(out[:, 2] - self.z(out[:, 0], out[:, 1])) > HIDDEN: raise ValueError("reach runs over the jaw's edge: skin that the front view does not show would be cut out; make it less wide or less far down")
        def rim(Q):
            """The edges with a face on one side only, each in the direction its face has it."""
            e = np.vstack([np.stack([Q[:, i], Q[:, (i + 1) % 4]], 1) for i in range(4)])
            both = set(map(tuple, e.tolist()))
            return [(a, b) for a, b in e.tolist() if (b, a) not in both]
        before, whole = set(rim(Q)), Q
        Q = np.delete(Q, patch, 0)
        edge = [e for e in rim(Q) if e not in before]
        after = dict(edge)
        loop = [edge[0][0]]
        while after.get(loop[-1], loop[0]) != loop[0] and len(loop) <= len(edge): loop.append(after[loop[-1]])
        if len(loop) != len(edge): raise ValueError(f"the hole for the mouth has {len(edge)} edges, but {len(loop)} hang together: reach is too wide for this face")
        # the rings
        lips = self.drawn["neutral"]["lips"]
        ex, ey = wide * np.cos(ANGLE), np.where(np.sin(ANGLE) < 0, up, down) * np.sin(ANGLE)
        rings = []
        for t in RINGS:
            x, y = lips[:, 0] + (ex - lips[:, 0]) * t, lips[:, 1] + (self.y + ey - lips[:, 1]) * t
            rings.append(np.stack([x, y, self.z(x, y)], 1))
        if not np.isfinite(rings[-1]).all(): raise ValueError(beyond)
        self.slit = rings[0]
        base, last = len(V), len(V) + (len(RINGS) - 1) * N
        P = np.vstack([V] + rings)
        new = [t for a, b, c, d in base + grid(len(RINGS), N, True) for t in ((a, b, c), (a, c, d))]
        # the seam between the last ring and the hole's edge
        at = np.array([np.arctan2((V[i, 1] - self.y) / tall(V[i, 1]), V[i, 0] / wide) % (2 * np.pi) for i in loop])
        j = int(np.argmin(np.minimum(at, 2 * np.pi - at)))
        loop, at = loop[j:] + loop[:j], np.r_[at[j:], at[:j]]
        step = np.diff(at)
        back = np.median(step[abs(step) < 3]) < 0
        if back: loop = [loop[0]] + loop[:0:-1]
        facing = draw.normals(V, split(whole)) * (-1 if back else 1)
        new += [(last + a, b, c) if of_edge else (last + a, last + b, c) for of_edge, a, b, c in self.seam(rings[-1], V[loop], facing[loop], loop)]
        # rings and seam hang together as strips, wound as the hole's edge asks: turned all at once or not at all
        new, kept = np.array(new), split(Q)
        if back: new = new[:, ::-1]
        used = np.unique(kept)
        number = np.full(len(P), -1); number[used] = np.arange(len(used)); number[base:] = len(used) + np.arange(len(P) - base)
        self.points, self.triangles, self.base = np.vstack([V[used], P[base:]]), number[np.vstack([kept, new])], len(used)

    @staticmethod
    def seam(ring, edge, facing, loop):
        """Triangles between two closed rows of points that start side by side: of all ways round, the one with the fewest triangles folded over, and among those the shortest. A folded one shows as a dark fleck of outline; choosing step by step runs into places where every next one folds.
        facing: the surface's normal at each point of edge. Returns (True, ring point, next edge point, edge point) or (False, ring point, next ring point, edge point), edge points by their number in loop."""
        L = len(edge)
        E, F, R = edge[np.arange(L + 1) % L], facing[np.arange(L + 1) % L], ring[np.arange(N + 1) % N]
        def cost(p, q, r, n, across): return 1e6 * ((np.cross(q - p, r - p) * n).sum(-1) < 0) + np.linalg.norm(across, axis=-1)      # one fold weighs more than any length
        by_edge = cost(R[None], E[1:, None], E[:-1, None], (F[1:] + F[:-1])[:, None], E[1:, None] - R[None])
        by_ring = cost(R[None, :-1], R[None, 1:], E[:, None], F[:, None], E[:, None] - R[None, 1:])
        total, from_edge = np.full((L + 1, N + 1), np.inf), np.zeros((L + 1, N + 1), bool)
        total[0, 0] = 0
        for i in range(L + 1):
            for j in range(N + 1):
                if i and total[i - 1, j] + by_edge[i - 1, j] < total[i, j]: total[i, j], from_edge[i, j] = total[i - 1, j] + by_edge[i - 1, j], True
                if j and total[i, j - 1] + by_ring[i, j - 1] < total[i, j]: total[i, j], from_edge[i, j] = total[i, j - 1] + by_ring[i, j - 1], False
        way, i, j = [], L, N
        while i or j:
            if from_edge[i, j]: i -= 1; way.append((True, j % N, loop[(i + 1) % L], loop[i]))
            else: j -= 1; way.append((False, j, (j + 1) % N, loop[i % L]))
        return way[::-1]

    def drop(self, P, chin):
        """How far points go down with the chin."""
        (y, long), (z, fade), (throat, soft) = self.jaw
        return chin * ease((P[..., 1] - y) / long) * ease((z - P[..., 2]) / fade) * (1 - ease((P[..., 1] - throat) / soft))

    def shape(self, name):
        d = self.drawn[name or "neutral"]
        V, lips, wide_open, chin = self.points.copy(), self.slit.copy(), bool(name) and d.get("open", False), d.get("chin", 0) if name else 0
        if name: lips[:, :2] = d["lips"]
        top, low, half = lips[:, 1].min(), lips[:, 1].max(), lips[:, 0].max()
        mid = (lips[0, 1] + (top + low) / 2) / 2
        tall, deep = max(mid - top, low - mid) + self.above, (d.get("deep", 0) if name else 0) * (low - top)
        def back(x, y):      # deepest at the corners, nothing in the middle of the face: from the side the open mouth is a notch
            return deep * np.minimum(np.abs(x) / half, 1) ** 2 * (1 - ease((np.abs(x) - half) / (self.cheek - half))) * np.cos(np.pi / 2 * np.clip((y - mid) / tall, -1, 1)) ** 2 * (1 - ease((self.nose[0] - y) / self.nose[1]))
        def on(x, y, opened=float(wide_open)):      # the face at a height, the chin already down
            r = np.asarray(y, float) * 1.
            for _ in range(6): r = y - chin * ease((r - self.jaw[0][0]) / self.jaw[0][1])
            return self.z(x, r, opened) + back(x, y)
        if name:
            head, P = V[:self.base], V[self.base:].reshape(len(RINGS), N, 3)
            head[:, 1] += self.drop(head, chin)
            head[:, 2] += back(head[:, 0], head[:, 1]) * (1 - ease((head[:, 2] - self.behind[0]) / self.behind[1]))
            still = P[-1].copy(); still = np.stack([0 * still[:, 0], self.drop(still, chin)], 1)
            P[..., :2] += (lips - self.slit)[None, :, :2] * FADE[:, None, None] + still[None] * (1 - FADE)[:, None, None]
            P[..., 2] = on(P[..., 0], P[..., 1], wide_open * FADE[:, None])
            lips[:, 2] = on(lips[:, 0], lips[:, 1])
        parts = [("skin", V, self.triangles)]
        # the hollow
        last, c, bag = lips[:, 2].max(), np.array([0, (top + low) / 2]), []
        for size, deeper, flat in ((1, 0, 0), (1.01, 1.2, .15), (1.02, 3, .4), (.97, 7, .8), (.8, 11, 1)):
            bag.append(np.column_stack([c + (lips[:, :2] - c) * size, lips[:, 2] * (1 - flat) + (last + 3) * flat + deeper]))
        bag.append(np.array([[0, c[1], last + 15]]))
        parts.append(("mouth_in", np.vstack(bag), np.vstack([split(grid(5, N, True)), [(4 * N + j, 4 * N + (j + 1) % N, 5 * N) for j in range(N)]])))
        # what is seen in it
        lower, upper = lips[:N // 2 + 1][::-1], np.vstack([lips[N // 2:], lips[:1]])
        D, U = (lambda x, lip=lip: np.interp(x, np.maximum.accumulate(lip[:, 0]), lip[:, 1]) for lip in (lower, upper))
        s = np.sin(np.linspace(-np.pi / 2, np.pi / 2, 41))
        for kind, key, lift in self.inside:
            seen = d.get(key) if name else None
            if seen is None: x = s * half * .5; a = b = (U(x) + D(x)) / 2; lift = max(lift, 2.2)      # not drawn: flat behind the lips
            elif seen[2] is None: x, a, b = self.mound(s, half, *seen[:2], U, D)
            else: x, a, b = self.row(s, *seen, U, D)
            a, b = np.minimum(a, b), np.maximum(a, b)
            Y = a + (b - a) * np.linspace(0, 1, 6)[:, None]; X = np.broadcast_to(x, Y.shape)
            q = np.clip((Y - U(x)) / np.maximum(D(x) - U(x), .5), 0, 1)
            z = on(x, U(x)) * (1 - q) + on(x, D(x)) * q
            parts.append(sheet(kind, np.stack([X, Y, z + lift + 3.2 * q * (1 - q) * np.maximum(last - z, 0)], -1)))
        return parts + self.lines(d, lips, wide_open, on)

    @staticmethod
    def mound(s, half, x, y, U, D):
        """A tongue: its upper edge as drawn, falling away beside what is drawn, down to the lower lip."""
        at = s * min(half * .97, x[-1] * 1.06)
        fit = np.polyfit(np.r_[-x[::-1], x], np.r_[y[::-1], y], 4)
        edge = np.polyval(fit, np.clip(np.abs(at), 0, x[-1])) + np.maximum(np.abs(at) - x[-1], 0) * 3
        return at, np.clip(edge, U(at), D(at)), D(at) + .2

    @staticmethod
    def row(s, x, top, bottom, U, D):
        """A row of teeth with rounded ends."""
        at = s * (x[-1] + .4)
        end, y = (1 - np.abs(s) ** 14) ** .5, np.interp(np.abs(at), x, bottom)
        if top is None: a = U(at) - .2; return at, a, a + (np.minimum(y, D(at)) - a) * end
        t = np.interp(np.abs(at), x, top); c = (t + y) / 2
        return at, c + (t - c) * end, c + (y - c) * end

    def lines(self, d, lips, wide_open, on):
        """The drawn line round the lips, fading into the skin in three steps."""
        if wide_open:
            t = np.roll(lips, -1, 0) - np.roll(lips, 1, 0)
            t = t[:, :2] / np.maximum(np.linalg.norm(t[:, :2], axis=1, keepdims=True), 1e-9)
            out = np.stack([t[:, 1], -t[:, 0]], 1); out = even(out * np.sign(out[N // 4, 1]))
        else: out = np.stack([0 * ANGLE, np.sign(np.sin(ANGLE) + 1e-9)], 1)
        strength = d.get("line")
        if strength is None: strength = np.ones(N) if wide_open else np.clip(np.abs(np.sin(ANGLE)) * 2.6, .0, 1) ** .7
        parts = []
        for kind, i, lift in (("mouth_line_soft", 3, .25), ("mouth_line_mid", 2, .32), ("mouth_line", 1, .4)):
            rows = []
            for r in ([self.open_line[0], 0, *self.open_line[1:1 + i]] if wide_open else np.linspace(0, self.closed_line[i - 1], 2 + i)):
                p = np.column_stack([lips[:, :2] + out * (r * strength)[:, None], 0 * ANGLE])
                p[:, 2] = (lips[:, 2] if wide_open and not rows else on(p[:, 0], p[:, 1])) - lift
                rows.append(p)
            parts.append(sheet(kind, np.stack(rows), True))
        return parts
