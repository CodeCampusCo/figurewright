"""A finished VRM file's lines over the drawings, to see where they part: red the outline, blue the edges inside it, where one thing stands in front of another (ear, nose, jaw).

    python3 check/overlay.py <character>[/<outfit>] out.png [expression]

Draws every view in the character's sheet.json that has "over": {"yaw": degrees, 90 with the face to the picture's left; "at": [x, y], the pixel where the middle of the head (x and depth 0) shows at "height" metres; "metre": metres in a pixel}. Its "box" is what is shown. Needs numpy; drawings as PNG of 8 bits a channel, no palette, not interlaced."""
import json, os, sys
import numpy as np
import look
from look import draw

FINE = 5      # pixels of the picture to one of the drawing
STEP = 2      # an edge inside: the surface jumps in depth by more than so many pixels of the drawing


def depth(vrm, given, box, over):
    """How near everything in box is, at FINE times its size."""
    (x0, y0, x1, y1), (x, y), m = box, over["at"], over["metre"]
    wide = max(x1 - x0, y1 - y0)
    centre = draw.axes(over["yaw"])[0] * (x0 + wide / 2 - x) * m + [0, (y0 + wide / 2 - y) * m - over["height"], 0]
    return draw.picture(vrm.face(given, over["yaw"]), over["yaw"], 0, centre, wide * m, wide * FINE, 1)[1][:(y1 - y0) * FINE, :(x1 - x0) * FINE]


def lines(near, jump):
    """The outer edge, and the edges inside it."""
    near = np.pad(near, 1, "edge")      # roll brings the far side in
    there = near > draw.NOTHING / 10
    outer, inner = np.zeros((2, *there.shape), bool)
    for way in (0, 1):
        for by in (1, -1):
            beside, by_near = np.roll(there, by, way), np.roll(near, by, way)
            outer |= there & ~beside
            inner |= there & beside & (near - by_near > jump)
    return [(e | np.roll(e, 1, 0) | np.roll(e, 1, 1))[1:-1, 1:-1] for e in (outer, inner)]


if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    name, out, expression = (sys.argv[1:] + [""])[:3]
    name, _, outfit = name.partition("/")
    home = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../characters", name)
    vrm = look.Vrm(os.path.join(home, "out", outfit, name + ".vrm"))
    views = {k: v for k, v in json.load(open(os.path.join(home, "sheet.json")))["views"].items() if "over" in v}
    if not views: sys.exit('no view in sheet.json has "over"\n\n' + __doc__)
    given, pictures = {expression: 1} if expression else {}, []
    toons = [t for m in vrm.g["materials"] if "outlineWidthFactor" in (t := m.get("extensions", {}).get("VRMC_materials_mtoon", {}))]
    near = {}
    for share in (.5, 0):      # half as wide, the outline's edge is the middle of the drawn line; without it, only the shapes themselves are left
        was = [t["outlineWidthFactor"] for t in toons]
        for t in toons: t["outlineWidthFactor"] *= share
        near[share] = [depth(vrm, given, v["box"], v["over"]) for v in views.values()]
        for t, w in zip(toons, was): t["outlineWidthFactor"] = w
    for v, whole, bare in zip(views.values(), near[.5], near[0]):
        x0, y0, x1, y1 = v["box"]
        p = draw.load(os.path.join(home, "sheets", v["image"]))[y0:y1, x0:x1].repeat(FINE, 0).repeat(FINE, 1) * .6 + 100
        jump = STEP * v["over"]["metre"]
        p[lines(bare, jump)[1]], p[lines(whole, jump)[0]] = (0, 90, 255), (230, 0, 0)
        pictures.append(p)
    tall = max(map(len, pictures))
    draw.save(np.hstack([np.pad(p, ((0, tall - len(p)), (0, 0), (0, 0)), constant_values=255) for p in pictures]), out)
    print("from the left:", ", ".join(views))
