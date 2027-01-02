"""A mouth cut into an egg: how Slit is called, and the check of its seam. Needs no character.

    python3 check/mouth.py [out.png]

Builds the head at two mesh steps and two reaches, and one with a neck where the reach runs over the jaw's edge, which has to be refused; prints FAULT and ends with 1 when the skin has an open edge other than the lips', a face wound against its neighbour, a face of the seam folded over in any shape, or two shapes with different points."""
import os, sys
import numpy as np
sys.path[0] = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../tool")      # in place of this folder, which has a mouth.py too: this one
import draw
from field import least, nets
from kit import Piece
from mouth import N, Slit, split
from surface import Surface

CENTRE, SIZE = np.array([0, 75, 0]), np.array([52, 75, 60])      # the head: crown at y 0, chin at 150, face towards z -60
LIPS = 118.
COLOURS = {"skin": (245, 214, 190), "mouth_in": (92, 38, 40), "mouth_tongue": (226, 134, 130), "mouth_teeth": (250, 249, 248), "mouth_line": (90, 50, 45), "mouth_line_mid": (160, 120, 100), "mouth_line_soft": (210, 175, 150)}


def egg(x, y, z): return (1 - np.sqrt(sum(((v - c) / s) ** 2 for v, c, s in zip((x, y, z), CENTRE, SIZE)))) * SIZE.min()


def outline(half, up, down, corner=0.):
    """120 places: the corner at x > 0, the lower lip to the other corner, the upper lip back."""
    a = np.arange(N) * 2 * np.pi / N
    x, s = np.cos(a), np.sin(a)
    return np.stack([half * x, LIPS + np.where(s > 0, down, up) * s - corner * x ** 2], 1)


def mouths():
    """What the drawings would give: outlines, and the parts seen inside over x >= 0."""
    x = np.linspace(0, 11, 12)
    return {
        "neutral": dict(lips=outline(14, 0, 0)),
        "aa": dict(lips=outline(13, 9, 15), open=True, deep=.2, chin=4, tongue=(x, LIPS + 6 + .03 * x ** 2, None), teeth_up=(x * .8, None, LIPS - 5 - .02 * x ** 2)),
        "happy": dict(lips=outline(19, 3, 15, 6), open=True, deep=.2, tongue=(x, LIPS + 5 + .03 * x ** 2, None)),
        "relaxed": dict(lips=outline(17, 0, 0, 3)),
    }


def necked(x, y, z): return -least(-egg(x, y, z), -np.minimum(20 - np.hypot(x, z - 26), np.minimum(y - 90, 190 - y)), 4)      # the neck stands back, so that there is a jaw


def head(step, reach, form=egg, behind=(-20, 16)):
    points, quads = nets(form, CENTRE - SIZE - 6, CENTRE + SIZE + [6, 46, 6], step)
    face = Surface(points, split(quads), CENTRE)
    return Slit(points, quads, face, mouths(), LIPS, reach, cheek=36, nose=(100, 6), behind=behind, jaw=((LIPS, 25), (0, 30), (150, 14)))


def faults(points, triangles, lips):
    """lips: the points of the slit, the only place where edges may be open."""
    e = np.vstack([triangles[:, [0, 1]], triangles[:, [1, 2]], triangles[:, [2, 0]]])
    _, same = np.unique(e, axis=0, return_counts=True)
    pair, times = np.unique(np.sort(e, 1), axis=0, return_counts=True)
    open_ = pair[times == 1]
    inner = np.isin(open_, lips).all(1)
    return dict(open_elsewhere=int((~inner).sum()), lips_not_open=N - int(inner.sum()), wound_against=int((same > 1).sum()), edges_of_three=int((times > 2).sum()))


def folded(points, triangles, base):
    """Faces of the seam, between the head's own points and those of the mouth (from number base on), that look the other way than the surface round them. They show as dark flecks of outline."""
    a, b, c = (points[triangles[:, k]] for k in range(3))
    against = (np.cross(b - a, c - a) * draw.normals(points, triangles)[triangles].mean(1)).sum(1) < 0
    mouth = triangles >= base
    return int((against & mouth.any(1) & ~mouth.all(1)).sum())


def pieces(parts):
    """What a head.py gives to kit.Model: the kit has x, depth towards the viewer, and down, in one Piece for each part. Model.add takes a function state -> Piece; the points of every state are the same ones."""
    return [Piece(np.column_stack([v[:, 0], -v[:, 2], v[:, 1]]), [tuple(t) for t in triangles.tolist()], material) for material, v, triangles in parts]


if __name__ == "__main__":
    bad = False
    for step in (3., 1.6):
        for reach in ((27, 13, 22), (32, 20, 27)):
            m = head(step, reach)
            _, points, triangles = m.rest[0]
            found = faults(points, triangles, np.arange(m.base, m.base + N))
            found["shapes_unlike"] = sum(len(a[1]) != len(b[1]) or not np.array_equal(a[2], b[2]) or not np.isfinite(b[1]).all() for parts in m.shapes.values() for a, b in zip(m.rest, parts))
            found["seam_folded"] = {k: n for k, parts in {"neutral": m.rest, **m.shapes}.items() if (n := folded(*parts[0][1:], m.base))}
            wrong = {k: v for k, v in found.items() if v}
            bad |= bool(wrong)
            print("FAULT" if wrong else "OK", f"step {step:g}, reach {reach}: {len(points)} points", wrong or "")
    try:
        head(1.6, (27, 13, 22), necked, (10, 16))
        print("OK with a neck")
    except ValueError as e: bad = True; print("FAULT a sound reach is refused:", e)
    try: head(1.6, (30, 13, 34), necked, (10, 16)); bad = True; print("FAULT a reach over the jaw's edge is taken")
    except ValueError as e: print("OK refused:", e)
    print("shapes:", *m.shapes)
    print("parts:", *(p.m[0] for p in pieces(m.rest)))
    if out := next((a for a in sys.argv[1:] if a.endswith(".png")), None):      # run by Blender, its own words stand there too
        colour = lambda k: [c / 255 for c in COLOURS[k]]
        show = lambda parts, yaw: draw.picture([(v, t, colour(k), [c * .85 for c in colour(k)] if k == "skin" else colour(k)) for k, v, t in parts], yaw, 0, CENTRE, 170, 300)[0]
        draw.save(np.vstack([np.hstack([show(parts, yaw) for parts in (m.rest, *m.shapes.values())]) for yaw in (0, 45, 90)]), out)
    sys.exit(bad)
