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
