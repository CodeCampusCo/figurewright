"""A mouth drawn on a face, for every character: how somebody smiles is a set of numbers. Used by a character's head.py."""
import numpy as np
from kit import Piece, between, stroke

def mouth(face, y0, half, corner, open=0, flat=2.2, deep=2.3, sharp=.65, rise=.25, round=0, skew=0, teeth=0, bite=0, tongue=1, dimple=0, tick=1, gap=0, line=1.6, u=1.0):
    """Lengths are in the face's own units; y0: height of the closed lips' middle.
    half: half the width; corner: how far the corners are pulled up (+) or down (-); open: how far the lips part.
    flat: 2 bends the upper lip evenly, more keeps its middle straight and lifts only the ends; deep: 2 a round lower lip, more a square one; sharp: 1 pointed corners, .5 rounded ones; rise: share of the opening the upper lip takes.
    round: 1 an O; skew: -1..1, one side smiles more (+ the picture's right).
    teeth: height of the upper row, which belongs to the skull: it bends less than the lip and leaves the corners dark; bite: height of the lower row, closed against it; tongue: 0 none, 1 a mound, 2 fills the mouth.
    dimple: 0..1, a short line behind each corner; tick: 0..1, the small upturned stroke that ends each corner; gap: share of the closed lips' line left out in the middle; line: half width of the lips' line; u: size of a lift off the skin."""
    n = lambda x: np.asarray(x, float) / half; on = min(open / (6 * line), 1); yc = y0 - open * rise; ell = lambda t: np.sqrt(np.maximum(1 - t * t, 0)); lift = lambda t: corner * (1 + skew * t)
    up = lambda x: yc - (1 - round) * lift(n(x)) * np.abs(n(x)) ** flat - round * open * (.5 * ell(n(x)) - .25)
    low = lambda x: up(x) + open * (1 + .6 * skew * n(x)) * ((1 - round) * np.maximum(1 - np.abs(n(x)) ** deep, 0) ** sharp + round * ell(n(x)))
    hole = (up, low); xs = -half * np.cos(np.linspace(0, np.pi, 49)); p = between(face, xs, up, low, 1.0 * u, "mouth_in", 12)
    r = half * min(.28 + .3 * tongue, .92); xt = r * np.linspace(-1, 1, 25); base = yc + open * 1.02; hump = lambda x: base - tongue * open * .36 * np.maximum(1 - np.abs(x / r) ** 2.6, 0) ** .5 * (1 - .10 * np.exp(-(x / (.12 * r)) ** 2))
    p += between(face, xt, hump, lambda x: base + 0 * x, 1.7 * u, "mouth_tongue", 6, hole)
    w = .87 * half; xw = w * np.sin(np.linspace(-np.pi / 2, np.pi / 2, 41)); end = lambda x: np.maximum(1 - np.abs(x / w) ** 6, 0) ** .5
    edge = lambda x: up(x) + teeth * end(x) if round or not teeth else yc - .8 * (1 - round) * lift(n(x)) * np.abs(n(x)) ** 2 + teeth * end(x)
    p += between(face, xw, lambda x: np.minimum(up(x), edge(x)), edge, 2.0 * u, "mouth_teeth", 5, hole) + between(face, xw, edge, lambda x: edge(x) + bite * end(x), 2.0 * u, "mouth_teeth", 5, hole)
    b = min(bite / (4 * line), 1); inside = [x for x in np.linspace(-.9 * w, .9 * w, 25)]; p += stroke(face, [(x, float(np.clip(edge(x), up(x), low(x))), .45 * line * b * (1 - abs(x / w) ** 4)) for x in inside], 2.15 * u, "mouth_line", 40)
    q = np.linspace(-1, 1, 41); p += stroke(face, [(t * half, float(up(t * half)), line * (1 - .75 * abs(t) ** 12) * (on + (1 - on) * float(np.clip((abs(t) - gap) / .1 + .5, 0, 1)) if gap else 1)) for t in q], 2.4 * u, "mouth_line", 60) + stroke(face, [(t * half, float(low(t * half)), line * on * (1 - .8 * t ** 12)) for t in q], 2.3 * u, "mouth_line", 60)
    for k in (-1, 1):   # the corner, and the line the cheek makes behind it
        e = float(up(k * half)); g = (1 - round) * (1 + skew * k); s = line * dimple * max(g, 0)
        p += stroke(face, [(k * (half - 2 * line), e - 2.2 * line, .2 * line * tick), (k * half, e, .85 * line * (1 - round) * tick), (k * (half + line), e + 1.8 * line, .2 * line * tick)], 2.5 * u, "mouth_line", 8)
        p += stroke(face, [(k * (half + 2.4 * line), e - 7 * line, 0), (k * (half + 5.2 * line), e - 2.5 * line, .6 * s), (k * (half + 5.6 * line), e + 2 * line, .6 * s), (k * (half + 3.6 * line), e + 6 * line, 0)], 1.6 * u, "mouth_line", 14)
    return p

class Lips:
    """A mouth that is part of the head: a slit in its skin that opens into a hollow with teeth and a tongue, so that it is right from every side. The hollow's back wall (hollow: its distance) follows the row of teeth: from the side one looks in through one corner and would otherwise see out through the other. Takes the numbers of mouth(); rise, open and jaw work together: the lower lip swings down and back with the jaw.
    head: a Shell; ring, rows: the angles and heights of its grid; rest: the closed mouth's numbers; after: moves finished points (cheeks); soft: how far above and below the lips the skin gives way."""
    def __init__(self, head, ring, rows, y0, rest, line=1.6, u=1.0, soft=(26, 50), hollow=16, after=lambda p, s: p):
        self.head, self.y0, self.rest, self.line, self.u, self.soft, self.hollow, self.after = head, y0, {**dict(open=0, flat=2.2, deep=2.3, sharp=.65, rise=.25, round=0, skew=0, teeth=0, bite=0, tongue=1, dimple=0, tick=1, gap=0, jaw=0), **rest}, line, u, soft, hollow, after
        h = self.h = self.rest["half"]; rows = np.unique(np.r_[rows[(rows < y0 - .6) | (rows > y0 + .6)], y0]); self.m = int(np.argmin(abs(rows - y0)))
        ring = np.array(ring, float); w = float(head.w(y0 - self.rest["corner"])); c = np.degrees(np.arcsin(h / w)); ring[np.argmin(abs(ring - c))] = c; ring[np.argmin(abs(ring + c))] = -c; self.ring = ring
        x = w * np.sin(np.radians(ring)); front = abs(ring) < 90; self.cut = [j for j in range(len(ring)) if front[j] and abs(x[j]) < h - 1e-6]; self.left, self.right = self.cut[0] - 1, self.cut[-1] + 1
        near = lambda q, r: 1 - self.ease(q / r); bend = np.where(rows < y0, near(y0 - rows, soft[0]), near(rows - y0, 1.2 * soft[1])); v = rows[:, None] + (self.slit(x) - y0)[None] * front[None] * bend[:, None]; self.skin_ = head.at(ring[None], v)
    ease = staticmethod(lambda t: (lambda q: q * q * (3 - 2 * q))(np.clip(t, 0, 1)))
    def slit(self, x):
        """The closed lips' line on the resting face, running out level beyond the corners."""
        t = np.abs(np.asarray(x, float)) / self.h; return self.y0 - self.rest["corner"] * np.where(t <= 1, np.minimum(t, 1) ** self.rest["flat"], 1 - self.ease((t - 1) * self.h / 45))
    def shape(self, s):
        q = {**self.rest, **{k: v for k, v in s.items() if k in self.rest}}; half, o, r = q["half"], q["open"], q["round"]; yc = self.y0 - o * q["rise"]; ell = lambda t: np.sqrt(np.maximum(1 - t * t, 0))
        up = lambda t: yc - (1 - r) * q["corner"] * (1 + q["skew"] * t) * np.abs(t) ** q["flat"] - r * o * (.5 * ell(t) - .25)
        low = lambda t: up(t) + o * (1 + .6 * q["skew"] * t) * ((1 - r) * np.maximum(1 - np.abs(t) ** q["deep"], 0) ** q["sharp"] + r * ell(t)); return q, half, up, low
    def move(self, p, below, s):
        """Resting places on the skin -> where they are in the state s."""
        q, half, up, low = self.shape(s); p = np.asarray(p, float); x, d, v = p[..., 0], p[..., 1], p[..., 2]; t = np.clip(x / self.h, -1, 1); out = np.maximum(abs(x) - self.h, 0); line = self.slit(x); front = np.clip((d - 45) / 50, 0, 1)
        far = np.where(below, (v - line) / self.soft[1], (line - v) / self.soft[0]); near = (1 - self.ease(far)) * (1 - self.ease(out / 45)) * front; rest = self.slit(t * self.h)
        jaw = q["jaw"] * self.ease((v - self.y0 + 10) / 55) * np.clip((d - 45) / 70, 0, 1) * below; dv = (np.where(below, low(t), up(t)) - rest) * near + jaw
        side = (half - self.h) * t * (1 - self.ease(np.where(below, (v - line) / 45, (line - v) / 30))) * (1 - self.ease(out / 45)) * front; lim = .96 * self.head.w(v); on = lambda x: self.head.on(np.clip(x, -lim, lim), v)[..., 1]
        slide = np.where((front > 0) & (abs(side) > 1e-9), on(x + side) - on(x), 0); round_ = (1 - self.ease(out / 80)) * (1 - self.ease(np.where(below, (v - line) / 70, (line - v) / 55))) * front; back = self.pull(q) * t ** 2 * round_ - self.pout(q) * (1 - t ** 2) * (1 - self.ease(far)) * front   # a round mouth is pushed forward instead
        return self.after(np.stack([x + side, d + slide - .12 * dv * below - back, v + dv], -1), s)
    @staticmethod
    def pull(q):
        """How far the corners go back as the mouth opens: what makes the opening a notch in the profile."""
        return .7 * q["open"] * (1 - .85 * q["round"])
    @staticmethod
    def pout(q): return .15 * q["open"] * q["round"]
    def edges(self, s):
        """The lips' edges from corner to corner: upper, lower."""
        p = self.skin_[self.m, self.left:self.right + 1]; return self.move(p, np.zeros(len(p), bool), s), self.move(p, np.ones(len(p), bool), s)
    def skin(self, s, material="skin", inside="mouth_in"):
        """The whole head, closed: skin, and the hollow behind the lips."""
        g, m, n = self.skin_, self.m, len(self.ring); above = self.move(g[:m + 1], np.zeros(g[:m + 1].shape[:2], bool), s); under = self.move(g[m:], np.ones(g[m:].shape[:2], bool), s)
        idx = np.arange((m + 1) * n).reshape(m + 1, n); first = idx[m].copy(); first[self.cut] = (m + 1) * n + np.arange(len(self.cut)); base = (m + 1) * n + len(self.cut); lower = np.vstack([first, base + np.arange((len(g) - m - 1) * n).reshape(-1, n)])
        faces = [(int(k[i, j]), int(k[i, (j + 1) % n]), int(k[i + 1, (j + 1) % n]), int(k[i + 1, j])) for k in (idx, lower) for i in range(len(k) - 1) for j in range(n)]; pts = [above.reshape(-1, 3), under[0][self.cut], under[1:].reshape(-1, 3)]; mats = [material] * len(faces)
        U, L = self.edges(s); mid = (U + L) / 2; loop = np.vstack([U, L[-2:0:-1]]); core = np.vstack([mid, mid[-2:0:-1]]); ids = [int(idx[m, j]) for j in range(self.left, self.right + 1)] + [int(first[j]) for j in self.cut[::-1]]; c = len(loop); start = base + (len(g) - m - 1) * n; last = ids
        for k, (deep, tall, wide) in enumerate(((.05, 1.0, .99), (.14, 1.12, .96), (.35, 1.15, .88), (.7, 1.0, .72), (1, .5, .45))):
            q = core + (loop - core) * [1, 1, tall]; q[:, 0] *= wide; q[:, 1] = q[:, 1] * (1 - deep) + deep * np.minimum(core[:, 1].max() - self.hollow - 25 * (q[:, 0] / self.h) ** 2, q[:, 1] - 2) - 1.5; pts.append(q); now = list(range(start + k * c, start + (k + 1) * c)); faces += [(last[i], last[(i + 1) % c], now[(i + 1) % c], now[i]) for i in range(c)]; mats += [inside] * c; last = now
        return Piece(np.vstack(pts), faces + [tuple(last)], mats + [inside])
    def solid(self, rows, material): r = np.asarray(rows); n, c = r.shape[:2]; return Piece(r, [(i * c + j, i * c + (j + 1) % c, (i + 1) * c + (j + 1) % c, (i + 1) * c + j) for i in range(n - 1) for j in range(c)] + [tuple(range(c)), tuple(range((n - 1) * c, n * c))], material)
    def teeth(self, s):
        """Two curved rows. The upper one keeps its place in the skull but for the numbers teeth and bite."""
        q, half, up, low = self.shape(s); x = .95 * min(half, 1.1 * self.h) * np.sin(np.linspace(-np.pi / 2, np.pi / 2, 31)); f = x / max(abs(x)); depth = self.head.on(0 * x, 0 * x + self.y0)[..., 1] + self.pout(q) - 7 - (18 + .8 * self.pull(q)) * (x / self.h) ** 2; end = np.maximum(1 - abs(f) ** 8, .05) ** .5; edge = up(0) + q["teeth"] - .5 * q["corner"] * f ** 2 * (1 - q["round"])
        def row(top, bottom, back): return self.solid([[(a, d, t), (a, d + .8, (t + b) / 2), (a, d - .4, b), (a, d - 5, b), (a, d - 6, t)] for a, d, t, b in zip(x, depth - back, top, bottom)], "mouth_teeth")
        lower = edge + 1.2 if q["bite"] else 0 * edge + low(0) + 2; tall = q["bite"] or 9
        return row(edge - 14 * end, edge - 1e-3 + 0 * end, 0) + row(lower, lower + tall * end + 1e-3, 2.5 + .12 * max(low(0) - self.y0, 0))
    def tongue(self, s):
        q, half, up, low = self.shape(s); o = q["open"]; a = np.linspace(0, 2 * np.pi, 25)[:-1]; back = .12 * max(low(0) - self.y0, 0); front = float(self.head.on(0, self.y0)[1]) + self.pout(q) - 5 - back; r = .7 * half; high = max(o * .42 * q["tongue"], .5); floor = low(0) + .1 * o
        ring = lambda b: [(r * np.cos(b) * np.cos(k), front - 15 + 15 * np.cos(b) * np.sin(k), floor - high * np.sin(b) * (1 - .12 * np.exp(-(np.cos(b) * np.cos(k) / .16) ** 2))) for k in a]
        p = np.array([ring(b) for b in np.linspace(-.35, 1.5, 11)]); x = p[..., 0]; p[..., 1] -= (18 + self.pull(q)) * (x / self.h) ** 2; p[..., 2] = np.minimum(p[..., 2], low(np.clip(x / half, -1, 1)) + 1.5); return self.solid(p, "mouth_tongue")
    def lines(self, s):
        """The drawn lines, riding on the skin: the edges, the corners, the dimples."""
        q, half, up, low = self.shape(s); on = min(q["open"] / (6 * self.line), 1); t = np.sin(np.linspace(-np.pi / 2, np.pi / 2, 49)); x = t * self.h; out = Piece(); ln = self.line
        def ride(x, v, below, lift): return self.move(self.head.on(x, v, lift * self.u), np.full(np.shape(x), below), s)
        for below in (False, True):
            w = ln * (1 + on * (1 if not below else .8)) * (1 - .75 * abs(t) ** 12) * (on + (1 - on) * (np.clip((abs(t) - q["gap"]) / .1 + .5, 0, 1) if q["gap"] else 1)); k = np.linspace(-.35 * on, 1, 5)[:, None]; v = self.slit(x)[None] + (1 if below else -1) * k * w[None]
            out += Piece(ride(np.broadcast_to(x, v.shape), v, below, 1.3), [(i * 49 + j, i * 49 + j + 1, (i + 1) * 49 + j + 1, (i + 1) * 49 + j) for i in range(4) for j in range(48)], "mouth_line")
        class Skin:
            on = staticmethod(lambda x, v, lift=0: ride(np.asarray(x, float), np.asarray(v, float), False, lift))
        e = float(self.slit(self.h)); h = self.h
        for k in (-1, 1):
            g = (1 - q["round"]) * (1 + q["skew"] * k); z = ln * q["dimple"] * max(g, 0); c = q["tick"] * (1 - q["round"])
            out += stroke(Skin, [(k * (h - 2 * ln), e - 2.2 * ln, .2 * ln * c), (k * h, e, .85 * ln * c), (k * (h + ln), e + 1.8 * ln, .2 * ln * c)], 1.5, "mouth_line", 8) + stroke(Skin, [(k * (h + 2.4 * ln), e - 7 * ln, 0), (k * (h + 5.2 * ln), e - 2.5 * ln, .6 * z), (k * (h + 5.6 * ln), e + 2 * ln, .6 * z), (k * (h + 3.6 * ln), e + 6 * ln, 0)], 1.2, "mouth_line", 14)
        return out
