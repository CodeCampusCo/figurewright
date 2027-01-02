"""The inside of a mouth for any head: hollow, two arches of teeth, tongue. It knows nothing of the character.
Points are (x to her left, y down, d towards the viewer) in the head's own unit. A head hands over, measured on it at rest:
  lip      (y, d) of the line between the shut lips, at the face's middle
  hinge    (y, d) of the jaw's hinge, just before the ear's opening
  section  the face's own line seen from above at the height of the upper teeth's edge, [(x, d), ...] from the middle round her left side, past the widest place where the back teeth lie behind it. It is taken as straight between its points, and nothing is known of other heights: where the face falls back above it, over the upper teeth's gum, or narrows much to the chin, only a cut through the head shows whether all fits
and for each expression: rim, the ring of points of the lips' inner edge (from her right corner over the upper lip to the left one and back over the lower), turn, the jaw's angle in radians (turn_to() gives it), lift, how far the tongue's back is raised, and drop, how far the whole bite stands lower, both rows with jaw and tongue, as shares of the jaw's length. An upper lip that is drawn lower in one smile than in another needs the last; a real face does not.
The arches are the broadest ellipse that fits inside the face's section, less lips and cheeks, and no broader than a share of the head: where the lower row swings down the face is narrower. So the lips lie on the teeth, and a mouth's corner that moves must slide along that section: pulled straight back it would let the teeth through.
The upper teeth stand still with the skull; the lower teeth, the floor and the tongue's front turn with the jaw; the tongue's root hardly does. All sizes are shares of the jaw's length, from lip to hinge. Measures that no head can have are refused with a ValueError."""
import numpy as np
EDGE, CROWN, LEAN, OVER = .11, .16, .13, .012      # the upper teeth's edge above the line of the shut lips; a tooth's height with its gum; how far the lower jaw goes back under its teeth, above the chin; how far the upper row covers the lower
LIPS, CHEEK, DEEP, BITE, THICK = .06, .035, .45, .03, .028      # from the skin to the teeth in the middle and, at least, beside it; the arches' depth; how far the lower one stands behind the upper; a tooth's thickness
PALATE, FLOOR, THROAT = .17, .18, .5      # above and below the teeth's edge; behind the front teeth
BROAD = .52      # the arches' breadth at most, as a share of the section's

def finite(**given):
    for name, value in given.items():
        if not np.isfinite(np.asarray(value, float)).all(): raise ValueError(f"{name} holds a place that is no finite number")

class Mouth:
    def __init__(s, lip, hinge, section):
        finite(lip=lip, hinge=hinge, section=section); L = lip[1] - hinge[1]
        if not L > 0: raise ValueError(f"the jaw's hinge (depth {hinge[1]:g}) does not lie behind the lips (depth {lip[1]:g}): depth grows towards the viewer")
        s.long = L; s.hinge = hinge; s.edge = lip[0] - EDGE * L; x, d = np.array(section, float).T; s.front = d[0] - LIPS * L; s.low = s.front - BITE * L
        if len(x) < 2 or abs(x[0]) > LIPS * L or not x.max() > 0 or (np.diff(x)[:x.argmax()] < 0).any() or (np.diff(x)[x.argmax():] > 0).any(): raise ValueError("the section must run from the face's middle round her left side: its x begins at 0, rises to the widest place and only falls from there")
        t = np.linspace(0, 1, 200, endpoint=False)[:, None]; at, far = (np.r_[v, (v[:-1] + np.diff(v) * t).ravel()] for v in (x, d)); fall = (s.front - far + CHEEK * L) / (DEEP * L)      # the points and what lies between them
        k = (fall > 0) & (fall <= 1); s.half = float((at[k] / np.sqrt(1 - (1 - fall[k]) ** 2)).min(initial=BROAD * x.max()))      # the broadest ellipse that leaves the cheek its thickness everywhere, and its share of the head's width; skin before the front teeth or behind the arch sets no limit
        if d.min() > (most := s.arch(1)[1] + CHEEK * L): raise ValueError(f"the section ends at depth {d.min():g}, before the back teeth: measure it further round, to depth {most:g} at least")
        if s.half <= (least := (BITE + THICK + .01) * L): raise ValueError(f"the section leaves the arches {s.half:g} to each side, and the tongue needs more than {least:g}: a broader section, or a shorter way from lips to hinge")
    def arch(s, u, by=0):
        """The arch at u from -1, her right molars, over 0 to 1, set inward by a distance."""
        a = np.asarray(u) * np.radians(80); return (s.half - by) * np.sin(a), s.front - by - (DEEP * s.long - by) * (1 - np.cos(a))
    def turn_to(s, y, drop=0):
        """The jaw's angle that brings the lower front teeth's edge to this height. The drop comes first: turned down to a lowered upper row, the lower one would swing back from it."""
        finite(height=y, drop=drop); a, r = s.edge - OVER * s.long - s.hinge[0], s.low - s.hinge[1]; far = np.hypot(a, r); down = y - drop * s.long - s.hinge[0]
        if down > far: raise ValueError(f"the jaw is too short: its teeth reach down to {s.hinge[0] + far + drop * s.long:g} at most, and {y:g} is asked for: open the mouth less, or lay the hinge further back or lower")
        return max(0., np.arcsin(max(down / far, -1)) - np.arctan2(a, r))
    def turned(s, p, angle):
        y, d = p[..., 1] - s.hinge[0], p[..., 2] - s.hinge[1]; c, n = np.cos(angle), np.sin(angle); return np.stack([p[..., 0], s.hinge[0] + y * c + d * n, s.hinge[1] + d * c - y * n], -1)
    def build(s, rim, turn=0, lift=0, drop=0):
        """Pieces as {name: [(grid of points, closed round, material), ...]}."""
        finite(rim=rim, turn=turn, lift=lift, drop=drop); L = s.long; n = len(rim); x, y = rim[:, 0], rim[:, 1]; near = .05 * np.ptp(x); over = ((y + np.roll(y, -1)) * (np.roll(x, -1) - x)).sum() / 2      # how far the first lip lies under the second, summed up over x
        if n < 4 or n % 2 or x[0] > x.min() + near or x[n // 2] < x.max() - near or over > 1e-6 * L * np.ptp(x): raise ValueError(f"the rim ({n} points) must begin at her right corner, have the left one half way round and the upper lip before the lower: as many points on the one lip as on the other, y down")
        row = lambda x, y, d: np.stack(np.broadcast_arrays(np.asarray(x, float), y, d), -1); a = np.linspace(-1, 1, 25); out = {}; down = np.array([0, drop * L, 0])
        rise = .9 * CROWN * L * np.clip(np.abs(a) * 1.6 - .6, 0, 1) ** 2      # the rows get lower towards the back, the lower one less, or the bite would gape there
        def teeth(by, up):
            (x, d), (bx, bd) = s.arch(a, by), s.arch(a, by + THICK * L); edge = s.edge - OVER * L * (up < 0); gum = edge - up * CROWN * L; lean = LEAN * L * (up < 0); edge = edge - up * rise * (1 if up > 0 else .4); return np.stack([row(x, gum, d - lean), row(x, edge, d), row(bx, edge, bd), row(bx, gum, bd - lean)])
        x, d = s.arch(a, -.003 * L); w = .0035 * L * (.45 + .55 * np.minimum(np.abs(a) * 4, 1)); line = np.stack([row(x, s.edge - rise - w, d), row(x, s.edge - rise + w, d)]) + down      # where the rows meet
        out["teeth"] = [(teeth(0, 1) + down, False, "teeth"), (s.turned(teeth(BITE * L, -1), turn) + down, False, "teeth"), (line, False, "line")]
        # the hollow: from the lips' edge round the outside of both arches, over palate and floor to the throat
        b = np.pi * np.arange(n) / (n // 2); side, up = -np.cos(b), np.sin(b); h = np.abs(up) ** .5; rings = [rim + [0, 0, .8 / 236 * L], rim - [0, 0, CHEEK / 2 * L]]
        for reach, back, high, deep in ((.85, 0, 1, 1), (1, 0, 1, 1), (1, .6, 1.08, 1), (.8, 1, .9, .8)):
            x, d = s.arch(side * reach, -.004 * L); d = d * (1 - back) + (s.front - THROAT * L) * back
            top = row(x, s.edge - h * PALATE * high * L, d); under = s.turned(row(x, s.edge + h * FLOOR * deep * L, d - (BITE + h * LEAN) * L * (1 - back)), turn * (1 - .2 * back)) + down; w = np.where(up > 1e-9, 1., np.where(up < -1e-9, 0., .5))[:, None]; rings.append(top * w + under * (1 - w))
        rings.append(rings[-1].mean(0) + (rings[-1] - rings[-1].mean(0)) * .02 - [0, 0, .03 * L]); out["hollow"] = [(np.stack(rings), True, "inner")]
        # the tongue: as broad as the lower arch leaves room, tip low behind its front teeth, back rounded and rising towards the root
        across = np.sin(np.linspace(-1, 1, 15) * np.pi / 2); tip = s.low - (THICK + .01) * L; far = tip - (s.front - THROAT * L) - .02 * L; bx, bd = s.arch(np.linspace(0, 1.12, 60), (BITE + THICK + .01) * L)
        def tongue(t, under=0):
            w = np.interp(-(tip - t * far), -bd, bx) * np.sqrt(1 - (1 - min(.12 + t / .4, 1)) ** 2); top = s.edge + .02 * L - (.12 + lift) * L * (1 - (1 - t) ** 2)
            y = top + min(.035 * L, w / 3) * across ** 2 + ((1 - across ** 2) * under * L if under else .012 * L * np.exp(-(across / .25) ** 2) * np.sin(np.pi * t)); return s.turned(row(across * w, y, tip - t * far), turn * (1 - .7 * t)) + down
        light = [tongue(t) for t in (0, .1, .25, .45, .62)]; dark = [tongue(t) for t in (.62, .82, 1)] + [tongue(1, .06), tongue(.5, .06)]
        out["tongue"] = [(np.stack(dark), False, "tongue_shade"), (np.stack(light), False, "tongue"), (np.stack([dark[-1], tongue(.06, .035), light[0]]), False, "tongue")]
        return out
