"""Does the inside of a mouth stay under the skin, on a short round, a long narrow and a broad head? Needs no character.

    python3 check/mouth_inside.py

Three made-up heads, each with its own section, lips and hinge for tool/mouth_inside.py, open their mouths in five ways. In full, half and a quarter, mixed in straight lines from the shut mouth as a player does, no part may come nearer to the skin than NEAR, and the two rows of teeth may not run through each other. Measures that no head can have must be refused. Then the same is asked of faults planted here, which have to be found. OK or FAULT lines; ends with 1 when one is a FAULT."""
import os, sys
import numpy as np
sys.dont_write_bytecode = True
sys.path[0] = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../tool")      # in place of this folder, whose script has the same name
import mouth_inside
from mouth_inside import Mouth

soft = lambda v: np.clip(v, 0, 1) ** 2 * (3 - 2 * np.clip(v, 0, 1))
IN, OUT, ROWS = 20, 14, 14      # columns of the skin over the mouth, and beside it on each side; rows over and under it
NEAR = .005      # of the jaw's length. Measured on the first finished head with this piece: .006 or more in every shape, full, half and quarter, but for .001 at one place under the chin, the mouth open tall and round
UNDER = .085      # how far the lower teeth's edge stands below the lower lip's, in shares of the jaw's length, as on that head

# lengths in shares of the jaw's length, from lips to hinge, but for that one and half the width, in the head's unit. high: hinge above the lips; chin: below them; square: 2 is an ellipse seen from above; taper: low for a pointed chin; full: how far the lips stand out
HEADS = {
    "short round": dict(jaw=180., wide=175., high=.42, chin=.42, square=2.2, taper=3, full=.04),
    "long narrow": dict(jaw=.105, wide=.05, high=.44, chin=.5, square=2, taper=2.2, full=.1),
    "broad": dict(jaw=230., wide=230., high=.44, chin=.42, square=3, taper=4, full=.08)}
# half: the mouth's half width as a share of the head's; the rest in shares of the jaw's length: how far the corners and the upper lip's middle rise and the lower lip's sinks; lift, drop: for build(); bite: the teeth stay shut
MOUTHS = {
    "shut": dict(half=.22, corner=0, up=0, low=0),
    "tall": dict(half=.29, corner=.12, up=.16, low=.2),
    "smile": dict(half=.32, corner=.13, up=.165, low=.17),
    "wide": dict(half=.42, corner=.075, up=.06, low=.09, drop=.115, bite=True),
    "round": dict(half=.2, corner=-.06, up=.1, low=.2, lift=-.1),
    "small": dict(half=.06, corner=.01, up=.05, low=.02)}


class Head:
    """Points are (x, y down from the lips' line, d towards the viewer), the hinge at depth 0."""
    def __init__(s, jaw, wide, high, chin, square, taper, full):
        s.jaw, s.wide, s.square, s.taper, s.full = jaw, wide, square, taper, full * jaw; s.hinge = -high * jaw; s.chin = chin * jaw
        y = -.11 * jaw; r = np.sin(np.linspace(0, np.pi / 2, 40)) ** (2 / square)
        s.section = s.rest(r, y)[:, [0, 2]]; s.mouth = Mouth((0, jaw), (s.hinge, 0), s.section)
    def rest(s, r, y):
        """The skin at a share of the half width and a height: an oval at each height, closed below the chin, the lips a little before it."""
        r, y = np.broadcast_arrays(r, y); t = np.clip((y - s.hinge) / (s.chin - s.hinge), 0, 1); x = r * s.wide * (1 - t ** s.taper) / (1 - (s.hinge / (s.hinge - s.chin)) ** s.taper)
        d = (s.jaw - s.full) * np.sqrt(1 - t ** 8) * (1 - np.abs(r) ** s.square) ** (1 / s.square) + s.full * np.exp(-(x / (.3 * s.wide)) ** 2 - (y / (np.where(y < 0, .4, .2) * s.jaw)) ** 2)
        return np.stack([x, y, d], -1)
    def pose(s, half, corner, up, low, lift=0, drop=0, bite=False):
        """The skin's points and triangles, the piece's grids, the rim. The corners slide on the resting face, upper lip and cheeks too; chin and lower lip turn about the hinge until the lip is as low as asked, the corners not at all."""
        L = s.jaw; q = np.sin(np.linspace(-1, 1, IN + 1) * np.pi / 2); a = np.arcsin(half ** (s.square / 2)); side = np.sin(np.linspace(a, np.pi / 2, OUT + 1)[1:]) ** (2 / s.square); r = np.r_[-side[::-1], half * q, side]
        q = np.minimum(np.abs(r) / half, 1); ends = -corner * L * (1 - soft((np.abs(r) - half) / (1 - half))); rows = np.linspace(0, 1, ROWS)[:, None]
        edge = ends + (-up * L - ends) * (1 - q ** 2); top = -.75 * L; above = s.rest(r, top + (edge - top) * rows)
        e = np.sqrt(1 - q ** 2); edge = ends * (1 - e); under = s.rest(r, edge + (s.chin - edge) * rows); reach = np.hypot(s.hinge, L); turn = np.arcsin((low * L - s.hinge) / reach) - np.arctan2(-s.hinge, L)
        f = soft(rows / .35); w = np.stack([e, e, e ** 2], -1) * (1 - f[..., None]) + (soft(under[..., 2] / (.6 * L)) * f)[..., None]; under = under * (1 - w) + s.mouth.turned(under, turn) * w
        n = len(r); g = np.arange(ROWS * n).reshape(ROWS, n); both = []
        for start in (0, ROWS * n): A, B, C, D = (start + k.ravel() for k in (g[:-1, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1])); both += [np.stack([A, B, C], 1), np.stack([A, C, D], 1)]
        lips = slice(OUT, OUT + IN + 1); rim = np.vstack([above[-1, lips], under[0, lips][-2:0:-1]])
        parts = s.mouth.build(rim, 0 if bite else s.mouth.turn_to((low + UNDER) * L, drop), lift, drop)
        return np.vstack([above.reshape(-1, 3), under.reshape(-1, 3)]), np.vstack(both), {k: [np.hstack([g, g[:, :1]]) if closed else g for g, closed, _ in v] for k, v in parts.items()}, rim


def finer(g):
    """The grid with the middles of its edges and faces."""
    for _ in range(2): g = np.insert(g, np.arange(1, len(g)), (g[1:] + g[:-1]) / 2, 0).swapaxes(0, 1)
    return g


def room(P, V, T):
    """How far each point lies under the skin, below 0 outside, and the nearest place on it. Triangles are wound outwards."""
    A, B, C = (V[T[:, k]] for k in range(3)); mid = (A + B + C) / 3; size = np.sqrt(np.max([((k - mid) ** 2).sum(1) for k in (A, B, C)], 0)); far = np.sqrt(((P[:, None] - mid) ** 2).sum(2)); i, j = np.nonzero(far - size <= far.min(1)[:, None]); p, a, b, c = P[i], A[j], B[j], C[j]
    dot = lambda u, v: (u * v).sum(1); n = np.cross(b - a, c - a); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-30); at = p - n * dot(p - a, n)[:, None]; inside = (n != 0).any(1); best = np.full(len(p), np.inf); place = at.copy()
    for u, v in ((a, b), (b, c), (c, a)):
        inside &= dot(np.cross(v - u, at - u), n) >= 0; k = u + (v - u) * np.clip(dot(p - u, v - u) / np.maximum(dot(v - u, v - u), 1e-30), 0, 1)[:, None]; w = np.linalg.norm(p - k, axis=1); m = w < best; best[m] = w[m]; place[m] = k[m]
    place[inside] = at[inside]; w = np.linalg.norm(p - place, axis=1); order = np.lexsort((w, i)); first = order[np.r_[True, np.diff(i[order]) > 0]]
    return np.where(dot(p - place, n)[first] > .5 * w[first], -1, 1) * w[first], place[first]      # seen from the lips' edge a place beside it is neither under nor over the skin; it counts as under


def through(a, b):
    """How often an edge of one grid, or the line that splits one of its faces in two, runs through a face of the other. One that only touches may count too: the rows stand .002 of the jaw's length apart where they are closest."""
    def tris(g): A, B, C, D = (k.reshape(-1, 3) for k in (g[:-1, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1])); return np.vstack([np.stack([A, B, C], 1), np.stack([A, C, D], 1)])
    n = 0
    for g, h in ((a, b), (b, a)):
        p, q = (np.vstack([k.reshape(-1, 3) for k in v])[:, None] for v in ((g[:-1], g[:, :-1], g[:-1, :-1]), (g[1:], g[:, 1:], g[1:, 1:]))); A, B, C = (tris(h)[:, k][None] for k in range(3)); side = lambda p, a, b, c: np.einsum("...i,...i", np.cross(b - a, c - a), p - a)
        uvw = np.stack([side(C, p, q, A), side(A, p, q, B), side(B, p, q, C)]); all_ = uvw.sum(0); n += int((((side(p, A, B, C) > 0) != (side(q, A, B, C) > 0)) & ((uvw * np.sign(all_)).min(0) >= -1e-9 * np.abs(all_))).sum())      # an edge of a face counts as the face
    return n


def faults(rest, full, L):
    """For both poses and what lies between them: parts too near to the skin and teeth through teeth, as (share of the shape, what, distance in shares of the jaw's length, place). The heads are alike on both sides, so her left one is looked at. The hollow begins on the lips' edge and runs half a cheek straight back, so there it is near by its making: of that piece only what comes out is told, and an edge that leaves the lips'."""
    T = rest[1]; out = []
    for share in (1, .5, .25):
        mix = lambda a, b: a + (b - a) * share
        V = mix(rest[0], full[0]); parts = {k: [mix(a, b) for a, b in zip(v, full[2][k])] for k, v in rest[2].items()}; t = T[(V[T][..., 0] > -1e-9 * L).any(1)]
        for name, grids in parts.items():
            P = np.vstack([finer(g[2:] if name == "hollow" else g).reshape(-1, 3) for g in grids]); d, _ = room(P := P[P[:, 0] > -1e-9 * L], V, t); k = d.argmin(); out.append((share, name, d[k] / L, P[k] / L))
        g = finer(parts["hollow"][0][1:3]).reshape(-1, 3); d, _ = room(g, V, T); k = d.argmin()
        if d[k] < 0: out.append((share, "hollow beside the lips", d[k] / L, g[k] / L))
        if (off := np.linalg.norm(parts["hollow"][0][0, :-1] - mix(rest[3], full[3]), axis=1).max() / L) > .004: out.append((share, f"hollow begins {off:.3f} off the lips' edge", -off, None))
        if n := through(*parts["teeth"][:2]): out.append((share, f"the rows of teeth run through each other, {n} edges", -1, None))
    return out


def refusals(head, name):
    """Yields what the piece takes though no head can have it, or refuses though one can."""
    m, L = head.mouth, head.jaw; S = head.section; lip, hinge = (0, L), (head.hinge, 0); rim = lambda **k: head.pose(**{**MOUTHS["tall"], **k})[3]; good = rim(); most = m.hinge[0] + np.hypot(m.edge - .012 * L - m.hinge[0], m.low)      # as far down as the lower teeth's edge comes
    def refused(what, ask, word):
        try: ask()
        except ValueError as e: return None if word in str(e) else f"{what}: the message does not say why: {e}"
        return f"{what} is taken"
    for y in np.linspace(.02, .999, 7) * (most + .05 * L) - .05 * L:
        edge = m.build(good, m.turn_to(y))["teeth"][1][0][1, 12, 1]
        if abs(edge - max(y, m.edge - .012 * L)) > 1e-6 * L: yield f"{name}: asked for {y / L:.3f}, the lower teeth stand at {edge / L:.3f}"
    for found in (refused("a mouth open further than the jaw reaches", lambda: m.turn_to(most + .01 * L), "too short"),
                  refused("a tall mouth on a very short jaw", lambda: Mouth(lip, (head.hinge, .75 * L), S).turn_to(.4 * L), "too short"),
                  refused("a hinge before the lips", lambda: Mouth(lip, (head.hinge, 1.1 * L), S), "hinge"),
                  refused("a section without width", lambda: Mouth(lip, hinge, S * [0, 1]), "section"),
                  refused("a section of almost no width", lambda: Mouth(lip, hinge, S * [.05, 1]), "section"),
                  refused("a section from the side to the middle", lambda: Mouth(lip, hinge, S[::-1]), "section"),
                  refused("a section of both sides", lambda: Mouth(lip, hinge, np.vstack([S[:0:-1] * [-1, 1], S])), "section"),
                  refused("a section of the front alone", lambda: Mouth(lip, hinge, S[:8]), "section ends"),
                  refused("a rim of an odd number", lambda: m.build(good[:-1]), "rim"),
                  refused("a rim from her left corner", lambda: m.build(good * [-1, 1, 1]), "rim"),
                  refused("a rim with the lower lip first", lambda: m.build(np.roll(good[::-1], 1, 0)), "rim"),
                  refused("a rim that begins on the upper lip", lambda: m.build(np.roll(good, 5, 0)), "rim")):
        if found: yield f"{name}: {found}"


def measures():
    """Yields what is made wrongly of measures that a head can have, in jaws' lengths, and those that are no numbers and are taken."""
    lip, hinge = (0, 1), (-.4, 0)
    def made(what, ask):
        try: return ask(), None
        except ValueError as e: return None, f"{what} is refused: {e}"
    few = np.array([(0, 1), (.15, .942), (.385, .647), (.8, .3)]); arch = lambda m: np.stack(m.arch(np.linspace(0, 1, 200)), 1)
    m, wrong = made("a section of few points", lambda: Mouth(lip, hinge, few))
    if wrong or (least := (np.interp(arch(m)[:, 0], *few.T) - arch(m)[:, 1]).min()) < .034: yield wrong or f"a section of few points: between them {least:.3f} is left of the cheek"
    S = Head(**{**HEADS["long narrow"], "jaw": 1., "wide": .5}).section; m, wrong = made("a section", lambda: Mouth(lip, hinge, S)); u = 5e-5 / S[1, 0]
    n, more = made("a point close to the middle", lambda: Mouth(lip, hinge, np.insert(S, 1, S[0] + (S[1] - S[0]) * u, 0)))
    if wrong or more or abs(m.half - n.half) > 1e-9: yield wrong or more or f"a point close to the middle turns the arches from {m.half:.3f} to {n.half:.3f}"
    m, wrong = made("a head widest before its back teeth", lambda: Mouth(lip, hinge, [(0, 1), (.2, .97), (.4, .85), (.5, .7), (.49, .6), (.46, .45), (.3, -.2), (0, -.5)]))
    if wrong or m.half < .2: yield wrong or f"a head widest before its back teeth gets arches of {m.half:.3f}"
    if wrong := made("a cheek with a hollow", lambda: Mouth(lip, hinge, [(0, 1), (.2, .97), (.45, .86), (.6, .76), (.58, .69), (.59, .62), (.55, .5), (.35, .2)]))[1]: yield wrong
    if not made("", lambda: Mouth(lip, hinge, np.vstack([S, [(0, -.5), (-.2, -.45)]])))[1]: yield "a section that runs on to her right side is taken"
    m = Mouth(lip, hinge, S); smile = np.array([(-.2, -.08, .9), (-.04, -.012, 1), (0, -.01, 1), (.04, -.012, 1), (.2, -.08, .9), (.18, -.064, .9), (0, .035, 1), (-.18, -.064, .9)])
    if wrong := made("a smile whose lower points stand close to its corners", lambda: m.build(smile))[1]: yield wrong
    for bad in (np.nan, np.inf):
        spoilt = lambda a: np.where(np.arange(np.size(a)).reshape(np.shape(a)) == 5, bad, a)
        for what, ask in (("lip", lambda: Mouth((bad, 1), hinge, S)), ("hinge", lambda: Mouth(lip, (bad, 0), S)), ("section", lambda: Mouth(lip, hinge, spoilt(S))), ("rim", lambda: m.build(spoilt(smile))), ("height", lambda: m.turn_to(bad)), ("turn", lambda: m.build(smile, bad))):
            if "no finite number" not in (made("", ask)[1] or ""): yield f"{bad} in {what} is not refused as such"


def opened(head, mouth, spoil=lambda full: None):
    full = head.pose(**mouth); spoil(full); return faults(head.pose(**MOUTHS["shut"]), full, head.jaw)


def planted():
    """Spoils the piece or the skin and yields each fault with whether it was found where it is."""
    near = lambda found, *shares: {name for share, name, d, _ in found if share in shares and d < NEAR}
    def spoilt(name, value, head, mouth):
        kept = getattr(mouth_inside, name); setattr(mouth_inside, name, value)
        try: return near(opened(Head(**HEADS[head]), MOUTHS[mouth]), 1)
        finally: setattr(mouth_inside, name, kept)
    yield "arches as broad as the face", "teeth" in spoilt("BROAD", 9, "short round", "tall")
    yield "a lower row too close behind the upper", any("through" in k for k in spoilt("BITE", .01, "broad", "wide"))
    head = Head(**HEADS["broad"])
    def back(full): V, L = full[0], head.jaw; at = full[3][IN]; V[:, 2] -= .15 * L * np.exp(-((np.c_[np.abs(V[:, 0]), V[:, 1]] - at[:2]) ** 2).sum(1) / (.1 * L) ** 2)
    yield "a corner pulled straight back", "teeth" in near(opened(head, MOUTHS["smile"], back), 1)
    def out(full): full[2]["hollow"][0][1] += [0, 0, .04 * head.jaw]
    yield "the hollow's second ring before the lips", "hollow beside the lips" in near(opened(head, MOUTHS["tall"], out), 1)
    def off(full): full[2]["hollow"][0][0] += [0, 0, .2 * head.jaw]
    yield "a hollow that begins before the lips", any("off the lips" in k for k in near(opened(head, MOUTHS["tall"], off), 1))
    flat = np.array([[(0, 0, 0), (1, 0, 0)], [(0, 1, 0), (1, 1, 0)]], float); across = np.array([[(.3, .3, -.5), (.3, .3, .5)], [(.7, .7, -.5), (.7, .7, .5)]])
    yield "a face that runs through another just where that is split in two", through(flat, across) > 0
    valley = np.array([[(0, -1, 0), (1, 0, 1)], [(-1, 0, 1), (0, 1, 0)]], float); ridge = np.array([[(-1, 0, .25), (0, -1, -.75)], [(0, 1, -.75), (1, 0, .25)]])
    yield "two bent faces that meet within both their borders", through(valley, ridge) > 0
    head = Head(**HEADS["long narrow"]); found = opened(head, {**MOUTHS["wide"], "half": .95})
    yield "a corner that cuts through the teeth on its way round the head, and lies well at its end", "teeth" in near(found, .25) and not near(found, 1)
    m = head.mouth; a, r = m.edge - .012 * m.long - m.hinge[0], m.low
    def silent(y, drop=0):
        with np.errstate(invalid="ignore"): return max(0., np.arcsin((y - drop * m.long - m.hinge[0]) / np.hypot(a, r)) - np.arctan2(a, r))      # beyond the reach no number, and so no turn
    m.turn_to = silent; yield "a jaw that stays shut when asked for more than it reaches", any("further than the jaw reaches" in k for k in refusals(head, ""))


if __name__ == "__main__":
    bad = False
    for name, sizes in HEADS.items():
        head = Head(**sizes); L = head.jaw; wrong = [*refusals(head, name)]; least = []
        for mouth, how in MOUTHS.items():
            found = opened(head, how); least.append(min(found, key=lambda f: f[2])); wrong += [f"{mouth} at {share:g}: {part}" + (f" {d:.4f} of the jaw's length from the skin, at {np.round(at, 2)} of it" if at is not None else "") for share, part, d, at in found if d < NEAR]
        bad |= bool(wrong); _, part, d, at = min(least, key=lambda f: f[2]); print("FAULT" if wrong else "OK", f"{name}: nearest to the skin the {part}, {d:.4f} of the jaw's length", *wrong, sep="\n  " if wrong else " ")
    wrong = [*measures()]; bad |= bool(wrong); print("FAULT" if wrong else "OK", "measures of other heads are taken as they are, and none that is no number", *wrong, sep="\n  " if wrong else " ")
    for what, found in planted(): bad |= not found; print("OK found:" if found else "FAULT not found:", what)
    sys.exit(bad)
