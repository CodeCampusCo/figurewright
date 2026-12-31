"""Does a groove hide the line drawn on a nose once the head turns, and leave the nose's outline where it was? On a made-up nose that slants to one side.

    blender -b --factory-startup --python-exit-code 1 --python check/groove.py [-- out.png]

Pictures the nose with tool/draw.py from the front and turned to both sides, and counts what is seen of the line. Prints FAULT and ends with 1 when the line is not seen from the front, is still seen at the turn at which it shall be gone or is gone long before, when skin and walls leave a hole, when the sunk skin with its wider line would not draw the outline where the skin's own did, or when a groove that cannot work is not refused. out.png: the pictures, from -40 to 40 degrees."""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "tool")]
import draw
import vrm
from groove import Groove
from kit import Model, Piece
from surface import Surface

GONE, SCALE = 28, .0016      # degrees; metres in a pixel
WIDE, SIZE = 50, 500      # what a picture takes in, and its points
ROWS = [(70, -.6, 0, GONE), (74, -.7, .4, GONE), (84, -.9, .5, GONE), (92, -1.1, .5, GONE), (97, -.8, .7, GONE), (99, -.3, 0, GONE)]
TIP, DEEP = 94., 5.
EARLY, LATE = 8, 2      # degrees, chosen: before GONE - EARLY some of the line has to be seen, from GONE + LATE on none
SKIN, LINE = ((250, 220, 200),) * 2, ((200, 1, 1),) * 2


def nose():
    """Points and triangles, y down, z back: a rounded face, and on it a ridge that is steeper on one side."""
    x, y = np.meshgrid(np.arange(-40, 40.1, 1.3), np.arange(30, 130.1, 1.3))
    high = 16 * np.clip((y - 62) / 32, 0, 1) ** 1.2 * np.clip((106 - y) / 10, 0, 1) ** .5
    z = -60 * np.sqrt(1 - (x / 70) ** 2 - ((y - 80) / 110) ** 2) - high * np.exp(-(x / np.where(x < 0, 6, 8)) ** 2)
    n = x.shape[1]
    at = np.arange(x.size).reshape(x.shape)
    a, b, c, d = at[:-1, :-1].ravel(), at[:-1, 1:].ravel(), at[1:, 1:].ravel(), at[1:, :-1].ravel()
    return np.column_stack([x.ravel(), y.ravel(), z.ravel()]), np.vstack([np.column_stack([a, b, c]), np.column_stack([a, c, d])])


def turned(p, f, m): return Piece(np.column_stack([p[:, 0], -p[:, 2], p[:, 1]]), f, m)


def triangles(faces): return np.array([(f[0], f[i], f[i + 1]) for f in faces for i in range(1, len(f) - 1)])


def seen(parts, yaw, pitch=0):
    """How many points of the picture show the line, and the picture."""
    im = np.asarray(draw.picture([(p, f, *(np.array(c) / 255 for c in look)) for p, f, *look in parts], yaw, pitch, (0, 84, -70), WIDE, SIZE, 1)[0])
    return int(((im[..., 0] > 120) & (im[..., 1] < 60)).sum()), im


def open_edges(places, faces):
    """Edges with one face, points at the same place counted as one: their ends."""
    _, one = np.unique(np.round(places, 5), axis=0, return_inverse=True)
    t = one.ravel()[faces]
    e = np.sort(np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1)
    pair, times = np.unique(e[e[:, 0] != e[:, 1]], axis=0, return_counts=True)
    first = np.zeros(one.max() + 1, int)
    first[one.ravel()] = np.arange(len(places))
    return places[first[pair[times == 1]]]


def refused(change, moved=0, why="", **how):
    try: slot = Groove(P, T, skin, change(ROWS), TIP, **{"deep": DEEP, **how}); slot.kinds(["skin"] * len(T)); slot.points(P + [moved, 0, 0]); slot.lid(-draw.normals(P, T) * np.sign(draw.normals(P, T)[np.argmin(P[:, 2]), 2]))
    except ValueError as e:
        if why not in str(e): yield f"it was refused, but for another reason: {e}"
        return
    yield "it was not refused"


P, T = nose()
skin = Surface(P, T, np.array([0, 80., 0]), 120, 8)
slot = Groove(P, T, skin, ROWS, TIP, DEEP)
M = Model(SCALE, 0, 1.6, {"skin": SKIN, "skin_fold": SKIN, "line_nose": LINE, "line_nostril": LINE}, {})
head = M.add("Head", turned(slot.points(P), slot.faces, slot.kinds(["skin"] * len(T))), sheet=True)
slot.add(M, head, turned)
import bpy
from mathutils.kdtree import KDTree
made = {o.name: o for o in bpy.data.objects}
world = lambda p: M.world(turned(p, [], None).p)
foot, wall = slot.walls()[1:]
line, strip, _ = slot.line()
def drawn(name):
    """A made object as it is, back in the picture's places."""
    o = made[name]
    p = (np.array([v.co for v in o.data.vertices]) - world(np.zeros((1, 3)))) @ np.linalg.inv(world(np.eye(3)) - world(np.zeros((1, 3))))
    return p, triangles([f.vertices[:] for f in o.data.polygons]), *(LINE if o.data.materials[0].name.startswith("line") else SKIN)


parts = [drawn(n) for n in ("Head", "HeadGroove", "HeadLid", "ArtNose")]
bare = [(P, T, *SKIN), (line - [0, 0, 20], triangles(strip), *LINE)]      # the same line in front of the uncut nose: all of it is seen
row = {yaw: seen(parts, yaw) for yaw in range(-40, 41, 2)}


def hides():
    y, _, half, _ = np.array(ROWS, float).T
    whole = (np.diff(y) * (half[1:] + half[:-1])).sum() / (WIDE / SIZE) ** 2      # as many as the rows make it wide
    if not .85 * whole < seen(bare, 0)[0] < 1.15 * whole: yield f"before the uncut nose {seen(bare, 0)[0]} points of the line are seen, its rows make {whole:.0f}"
    if row[0][0] < .85 * whole: yield f"from the front only {row[0][0]} of {whole:.0f} points of the line are seen"
    for side in (-1, 1):
        if not row[side * (GONE - EARLY)][0]: yield f"it is gone already at {side * (GONE - EARLY)} degrees"
        late = [yaw for yaw in row if yaw * side >= GONE + LATE and row[yaw][0]]
        if late: yield f"it is still seen at {late[0]} degrees"


def whole():
    """The only new open edge is the walls' foot, above the sunk skin; nobody looks through beside the line."""
    for pitch in (-30, 0, 30):
        for yaw in range(-40, 41, 10):
            a, b = (np.abs(seen(x, yaw, pitch)[1] - 255).max(-1) < 1 for x in (parts, bare[:1]))
            if (a & ~b).any(): yield f"at {yaw} degrees, {pitch} up or down, one looks through it, {(a & ~b).sum()} points"
    corners = drawn("HeadGroove")[0][drawn("HeadGroove")[1]]
    if n := (np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1) < 1e-7).sum(): yield f"{n} triangles of its walls have no area"
    if (foot[:, 2] - skin.on(foot[:, 0], foot[:, 1])[:, 2]).max() > DEEP: yield "its walls reach below the sunk skin"
    places = np.vstack([slot.P, foot])
    e = open_edges(places, np.vstack([slot.T, triangles(wall) + len(slot.P)]))
    rim = np.abs(e[..., 0]).max(1) > 38, (e[..., 1].max(1) < 32) | (e[..., 1].min(1) > 128)
    inner = e[~(rim[0] | rim[1])]
    deep = {tuple(p) for p in np.round(foot[len(foot) // 2:], 4)}
    hole = [p for a in inner for p in a if tuple(np.round(p, 4)) not in deep]
    if hole: yield f"{len(hole)} open edges beside the groove's foot, the first at {np.round(hole[0], 1)}"


def outline():
    """The sunk skin, moved out along the normals of its object by the depth in its material, has to lie where the skin lay."""
    o = made["HeadLid"]
    deep = M.materials["skin_sunk"]["deep"]
    if abs(deep - DEEP * SCALE) > 1e-7: yield f"its material says {deep} m deep"
    at = np.array([v.co for v in o.data.vertices]) + normals(o) * deep
    was = world(P)
    off = np.array([np.linalg.norm(was - p, axis=1).min() for p in at]).max()
    if off > 2e-5: yield f"it would draw up to {off * 1000:.2f} mm beside the skin"
    lost = {tuple(p) for p in np.round(was[np.unique(T[slot.out])], 5)} - {tuple(p) for p in np.round(at, 5)}
    if len(lost) > .02 * len(np.unique(T[slot.out])) and np.array([np.linalg.norm(at - p, axis=1).min() for p in lost]).max() > 2e-5: yield "it lacks some of the skin that was taken out"
    if o.data.materials[0].name != "skin_sunk": yield "it has not the material that carries its depth"


def wound():
    """Every piece as the skin it stands for or meets, and no outline on a face that the cut has changed."""
    edges = lambda o, of=None: {(a if of is None else of[a], b if of is None else of[b]) for f in o.data.polygons for a, b in zip(f.vertices, [*f.vertices[1:], f.vertices[0]])}
    skin_, r = edges(head), slot.walls()[0]
    if [e for e in edges(made["HeadGroove"], np.r_[r, np.full(len(r), -1)]) if min(e) >= 0 and e[::-1] not in skin_]: yield "the walls look the other way than the skin they meet"
    at = KDTree(len(P))
    for i, p in enumerate(world(P)): at.insert(p, i)
    at.balance()
    same_place = lambda p: next((i for _, i, far in [at.find(p)] if far < 2e-5), None)
    lid = [same_place(np.array(v.co) + n * DEEP * SCALE) for v, n in zip(made["HeadLid"].data.vertices, normals(made["HeadLid"]))]
    old = {tuple(e) for t in T.tolist() for e in zip(t, [*t[1:], t[0]])}
    same = len(skin_ & old) > len({e[::-1] for e in skin_} & old)      # is the head wound as the triangles it was given?
    way = {t[k:] + t[:k] for t in map(tuple, (T if same else T[:, ::-1]).tolist()) for k in range(3)}      # whole faces: an edge inside the skin is there both ways
    if None in lid or [f for f in made["HeadLid"].data.polygons if tuple(lid[i] for i in f.vertices) not in way]: yield "the sunk skin looks the other way than it did"
    new = [same_place(v.co) is None for v in head.data.vertices]
    n = sum(head.data.materials[f.material_index].name == "skin" and any(new[i] for i in f.vertices) for f in head.data.polygons)
    if n: yield f"{n} faces with a moved or added point have an outline"


def normals(o):
    n = np.zeros((len(o.data.vertices), 3))
    for l in o.data.loops: n[l.vertex_index] = l.normal
    return n


def width():
    """What the file will say of its line: the skin's, and the depth."""
    g = {"materials": [{"name": n, "pbrMetallicRoughness": {}} for n in ("skin", "skin_sunk")]}
    vrm.toon(g, {"unlit": "^$", "outline": [["^skin", .0008]], "edge": [[".", 0]]}, {"skin": {"light": [1, .9, .8], "shade": [1, .9, .8]}, "skin_sunk": {"light": [1, .9, .8], "shade": [1, .9, .8], "deep": DEEP * SCALE}})
    a, b = (m["extensions"]["VRMC_materials_mtoon"]["outlineWidthFactor"] for m in g["materials"])
    if abs(b - a - DEEP * SCALE) > 1e-9: yield f"the skin's line is {a} m wide, the sunk skin's {b}"


bad = False
for what, faults in (("the line is hidden as the head turns", hides()), ("skin and walls leave no hole", whole()), ("the sunk skin draws the outline", outline()), ("its line is wider by its depth", width()), ("all is wound as the skin", wound()),
                     ("a line too wide for its depth", refused(lambda r: [(y, m, 4 * h, g) for y, m, h, g in r], why="too near the lid")), ("a lid deeper than the nose", refused(lambda r: r, deep=30., why="comes out")),
                     ("a line with a blunt end", refused(lambda r: [(*r[0][:2], .3, GONE), *r[1:]], why="two ends")), ("a turn below 0", refused(lambda r: [(y, m, h, -g) for y, m, h, g in r], why="between 0 and 90")), 
                     ("an expression that moves the nose", refused(lambda r: r, moved=1., why="an expression")), ("a line beside the skin", refused(lambda r: [(y + 200, *k) for y, *k in r]))):
    faults = list(faults)
    print("FAULT" if faults else "OK", what + "".join(": " + f for f in faults[:1]) + "".join(", " + f for f in faults[1:]))
    bad |= bool(faults)
print("points of the line seen, by degrees:", {yaw: n for yaw, (n, _) in row.items() if yaw % 4 == 0})
if "--" in sys.argv: draw.save(np.hstack([row[yaw][1] for yaw in range(-40, 41, 10)]), sys.argv[-1])
if bad: raise SystemExit(1)
