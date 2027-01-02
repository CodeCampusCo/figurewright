"""Pictures out of a finished VRM file, without a browser: outline, expressions and test motions as a player shows them.

    python3 check/look.py model.vrm out.png [faces|near|mouth|wink|under]
    python3 check/look.py model.vrm out.png <motion> <seconds> [<bone>] [caught]

faces: every expression, then some mixed and turned; near: the head large from front, 45 degrees and side; mouth: the open mouths from the side; wink: the winks with gaze and blinks on top; under: the head from below, shut and in aa.
A motion of motions/motions.json or of your own in local/motions, such as walk .4: the whole figure at that moment from eight sides; with a bone by VRM's name, such as leftLowerArm, the same sides close to its joint. Skirts and long hair hang as in the preview after holding that moment for a second, or, with caught, as they are in the middle of the swing; that needs node.
A pose that the preview holds (t-pose, arms-slanting, arms-overhead) or one made there by hand (the pose*... of a link, in quotes) goes in place of a motion, with 0 for the seconds; that needs node.
The names of the pictures are printed, row by row. Needs numpy (Blender's own python has it, or any python3 with numpy). Where to look is read from the file: the head from the points that hang on the head bone, mouth and eyes from what aa and blink move.
Not shown: images on materials, materials that let light through (BLEND) and perspective. Without node skirts and long hair stay stiff on the bone they hang from."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../tool"))
import draw, pose

BLINKS, LOOKS = ("blink", "blinkLeft", "blinkRight"), ("lookUp", "lookDown", "lookLeft", "lookRight")
SIDES = ((0, 45, 90, 135), (180, 225, 270, 315))
TALL, MIDDLE, CLOSE = 1.3, .6, .3      # shares of the height: what a picture of the figure takes in, how high its middle lies, and what one of a joint takes in. Chosen so that a raised arm fits
OPEN = ("happy", "aa", "oh", "surprised", "ee", "ih")
shown = lambda c: np.array([12.92 * v if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055 for v in c])      # colours in the file are linear


class Vrm(pose.Glb):
    """Places are metres as a picture has them: x to the character's left (the picture's right), y down, z backwards."""
    def __init__(self, file):
        super().__init__(file)
        x = self.g["extensions"]["VRMC_vrm"]
        self.expressions = {k: e for table in ("preset", "custom") for k, e in x["expressions"].get(table, {}).items()}
        head = x["humanoid"]["humanBones"]["head"]["node"]
        self.lift = self.g["nodes"][x["humanoid"]["humanBones"]["hips"]["node"]].get("extras", {}).get("lift", 0)
        self.parts, held = [], []
        for i, node in enumerate(self.g["nodes"]):
            if "mesh" not in node: continue
            if any(node.get("weights", []) + self.g["meshes"][node["mesh"]].get("weights", [])): raise pose.Unread("a shape that is moved before any expression")
            if "skin" in node and head not in self.g["skins"][node["skin"]]["joints"]: raise pose.Unread("a skin without the head bone")
            for p in self.g["meshes"][node["mesh"]]["primitives"]:
                self.parts.append((i, p))
                bone = self.g["skins"][node["skin"]]["joints"].index(head) if "skin" in node else -1
                if "JOINTS_0" in p["attributes"]:
                    share = (self.table(p["attributes"]["WEIGHTS_0"]) * (self.table(p["attributes"]["JOINTS_0"]) == bone)).sum(1)
                    held.append(self.table(p["attributes"]["POSITION"])[share > .5])
        self.head = self.box(np.vstack(held)) if sum(map(len, held)) else None

    @staticmethod
    def box(points):
        """centre and size"""
        p = points * [1, -1, -1]
        return (p.min(0) + p.max(0)) / 2, np.ptp(p, 0)

    def moved(self, expression):
        """The box round what an expression moves, more than a tenth as far as it moves anything."""
        steps = [(self.table(p["attributes"]["POSITION"]), sum(self.table(p["targets"][m["index"]]["POSITION"]) * m["weight"] for m in self.expressions[expression].get("morphTargetBinds", []) if m["node"] == i)) for i, p in self.parts]
        steps = [(v, np.linalg.norm(d, axis=1)) for v, d in steps if np.ndim(d)]
        most = max(d.max() for _, d in steps)
        return self.box(np.vstack([v[d > most / 10] for v, d in steps]))

    def weights(self, given):
        """What a player makes of the given weights: an expression may hold back blinks and gaze."""
        def left(key): return 1 - min(1, sum(k if self.expressions[e].get(key) == "blend" else k > 0 for e, k in given.items() if self.expressions[e].get(key, "none") != "none"))
        blink, look = left("overrideBlink"), left("overrideLookAt")
        return {e: k * (blink if e in BLINKS else look if e in LOOKS else 1) for e, k in given.items()}

    def held(self, i, p, stood):
        """For every point of a part how it is moved, in the world, when the nodes are where stood has them."""
        node = self.g["nodes"][i]
        skin = self.g["skins"][node["skin"]] if "skin" in node else None
        bones = stood[skin["joints"]] @ self.table(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1) if skin else stood[i][None]
        if (np.linalg.det(bones[:, :3, :3]) < 0).any(): raise pose.Unread("a bone that mirrors what hangs on it")      # its faces would be wound the other way
        if not skin: return bones
        weights = self.table(p["attributes"]["WEIGHTS_0"])
        return np.einsum("pk,pkij->pij", weights / np.maximum(weights.sum(1, keepdims=True), 1e-9), bones[self.table(p["attributes"]["JOINTS_0"]).astype(int)])

    def face(self, given, yaw=0, pitch=0, stood=None):
        """The parts for draw.picture, wound as in the file, with these expressions, and round them the outline: grown along the normals, its far side only. stood: from pose.stand; without it, as in the file."""
        out, w = [], self.weights(given)
        towards = draw.axes(yaw, pitch)[2] * [1, -1, -1]
        for i, p in self.parts:
            look = self.g["materials"][p["material"]]
            if look.get("alphaMode") == "BLEND": continue
            points, normals = self.table(p["attributes"]["POSITION"]).copy(), self.table(p["attributes"]["NORMAL"]).copy()
            for e, k in w.items():
                for m in self.expressions[e].get("morphTargetBinds", []):
                    if m["node"] != i: continue
                    t = p["targets"][m["index"]]
                    points += self.table(t["POSITION"]) * k * m["weight"]
                    if "NORMAL" in t: normals += self.table(t["NORMAL"]) * k * m["weight"]
            if stood is not None:
                h = self.held(i, p, stood)
                points, normals = np.einsum("pij,pj->pi", h[:, :3, :3], points) + h[:, :3, 3], np.einsum("pij,pj->pi", h[:, :3, :3], normals)
            faces = self.table(p["indices"])[:, 0].astype(int).reshape(-1, 3)
            toon = look.get("extensions", {}).get("VRMC_materials_mtoon", {})
            light = look.get("pbrMetallicRoughness", {}).get("baseColorFactor", [1] * 4)[:3]
            out.append((points * [1, -1, -1], faces, shown(light), shown(toon.get("shadeColorFactor", light))))
            if toon.get("outlineWidthMode") == "screenCoordinates": raise pose.Unread("an outline measured on the screen")
            if toon.get("outlineWidthMode", "none") != "none" and toon.get("outlineWidthFactor"):
                hull = points + normals / np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9) * toon["outlineWidthFactor"]
                a, b, c = (hull[faces[:, k]] for k in range(3))
                line = shown(toon.get("outlineColorFactor", [0, 0, 0]))
                out.append((hull * [1, -1, -1], faces[np.cross(b - a, c - a) @ towards < 0], line, line))
        return out

    def picture(self, given, yaw, centre, span, size, fine=2, pitch=0, stood=None):
        return draw.picture(self.face(given, yaw, pitch, stood), yaw, pitch, centre, span, size, fine, outwards=True)[0]


def sheet(vrm, kind):
    """The pictures of one kind: rows of (name, expressions, yaw), then centre, width in metres, pixels, pitch."""
    if vrm.head is None: raise pose.Unread("a file with nothing that hangs on the head")
    centre, size = vrm.head
    pitch = 0
    known = lambda w: all(e in vrm.expressions for e in w)
    name = lambda w, yaw: " ".join([f"{e} {k:g}" for e, k in w.items()] or ["neutral"]) + (f" at {yaw}" if yaw else "")
    if kind == "near": rows, span, wide = [[({}, 0), ({}, 45), ({}, 90)]], 1.1 * size.max(), 800
    elif kind == "under": rows, span, wide, pitch = [[(w, yaw) for yaw in (0, 42)] for w in ({}, {"aa": 1}) if known(w)], 1.2 * size.max(), 600, -55
    elif kind == "mouth":
        rows = [[({e: 1}, yaw) for e in OPEN if known([e])] for yaw in (83, 60, 42)]
        place, reach = vrm.moved("aa")
        centre, span, wide = np.array([0, place[1], place[2] - reach[2] / 2]), 1.6 * reach[1], 300
    elif kind == "wink":
        rows = [[({e: 1, **more}, 0) for more in ({}, {"lookUp": 1}, {"lookDown": 1}, {"lookLeft": 1}, {"blink": .5}, {"blink": 1}) if known(more)] for e in BLINKS[1:] if known([e])]
        place, reach = vrm.moved("blink")
        centre, span, wide = np.array([0, *place[1:]]), 1.15 * reach[0], 300
    else:
        all_ = [({}, 0)] + [({e: 1}, 0) for e in vrm.expressions if e != "neutral"]
        all_ += [v for v in (({"blink": .5, "ih": .5}, 0), ({"happy": 1}, 42), ({"aa": 1}, 42), ({"lookLeft": 1, "oh": .5}, 42), ({}, 90), ({"aa": 1}, 90)) if known(v[0])]
        rows, span, wide = [all_[i:i + 6] for i in range(0, len(all_), 6)], 1.2 * size.max(), 260
    return [[(name(w, yaw), w, yaw) for w, yaw in row] for row in rows], centre, span, wide, pitch


def row(vrm, stood, sides, bone=None, size=400):
    """The figure as it stands (from pose.stand or pose.swung) from these sides, or close to a bone's joint. It is in the middle wherever it has gone, at its own height over the floor; where it reaches out of the picture, the picture takes in more."""
    joint = lambda name: stood[vrm.g["extensions"]["VRMC_vrm"]["humanoid"]["humanBones"][name]["node"]][:3, 3] * [1, -1, -1]
    tall = vrm.box(np.vstack([vrm.table(p["attributes"]["POSITION"]) for _, p in vrm.parts]))[1][1]
    centre = joint(bone) if bone else joint("hips") * [1, 0, 1] - [0, MIDDLE * tall, 0]
    span = (CLOSE if bone else TALL) * tall
    if not bone:
        away = np.vstack([points for points, *_ in vrm.face({}, 0, 0, stood)]) - centre
        span = max(span, 2.04 * max(np.hypot(away[:, 0], away[:, 2]).max(), np.abs(away[:, 1]).max()))
    return np.hstack([vrm.picture({}, yaw, centre, span, size, stood=stood) for yaw in sides])


def main():
    file, out, kind = (sys.argv[1:] + ["faces"])[:3]
    draw.LIGHT = np.array([-.12, -.35, .93])
    more = sys.argv[5:]
    if caught := "caught" in more: more.remove("caught")
    if len(sys.argv) > 4 and len(more) < 2:
        if not (held := kind in pose.HELD or kind.startswith("pose*")): pose.known(kind)
        try: t = float(sys.argv[4])
        except ValueError: t = np.nan
        if not np.isfinite(t): sys.exit(f"seconds as a number, not {sys.argv[4]}")
        vrm = Vrm(file)
        if more and more[0] not in vrm.g["extensions"]["VRMC_vrm"]["humanoid"]["humanBones"]: sys.exit(f"no bone {more[0]}")
        swung = pose.swung(file, [{"motion": kind, "t": t, "caught": caught}], held)
        if held and swung is None: sys.exit(f"without node {kind} cannot be shown")
        stood = pose.stand(vrm, *pose.moment(kind, t)) if swung is None else swung[0]
        draw.save(np.vstack([row(vrm, stood, sides, *more) for sides in SIDES]), out)
        for sides in SIDES: print(" | ".join(f"{kind} at {yaw}" for yaw in sides))
        sys.exit()
    if kind not in ("faces", "near", "mouth", "wink", "under"): sys.exit(__doc__)
    vrm = Vrm(file)
    rows, centre, span, wide, pitch = sheet(vrm, kind)
    across = max(map(len, rows))
    pictures = [[vrm.picture(w, yaw, centre, span, wide, pitch=pitch) for _, w, yaw in line] + [np.full((wide, wide, 3), 255.)] * (across - len(line)) for line in rows]
    draw.save(np.vstack([np.hstack(r) for r in pictures]), out)
    for i, line in enumerate(rows): print(f"row {i + 1}:", " | ".join(n for n, *_ in line))


if __name__ == "__main__":
    try: main()
    except (pose.Unread, KeyError) as e: sys.exit(f"{sys.argv[1]} cannot be read here: {f'no {e}' if isinstance(e, KeyError) else e}")
