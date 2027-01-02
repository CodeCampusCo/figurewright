"""Does "shoulder": "fan" in parts.json carry the skin of a shoulder, and a sleeve on it, when the arm goes up, and does it let go cleanly where a program knows no constraints? Puts a made-up figure together with tool/assemble.py and moves the file that comes out.

    blender -b --factory-startup --python-exit-code 1 --python check/fan.py

How far each joint goes with the arm is measured by moving the arm, not taken from its name. OK or FAULT for each question; with a fault it ends with 1. Faults are planted in finished files: a question that does not find its own is a fault too."""
import json, os, subprocess, sys, tempfile
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "../tool"), HERE]      # the tool first: both have a chains.py
import chains, look, pose, stances, weights

OUT, LONG, HIGH, THICK, LOOSE = .14, .23, 1.3, .045, .006      # the arm's joint from the middle, the upper arm, the joint's height, half an arm, a sleeve's room
ROWS, ACROSS = 96, 32      # rings from the middle to the wrist, points round each
SHARES = (0, .25, .5, .75, 1)
STILL = 5e-5      # metres that rounding makes in a file and in the constraints
EVEN = .004      # of a share: what the writer's rounding and the smallest shares, which it leaves out, may take
WOUND = -1      # the tube is wound inwards
LONGER, THIN, SUNK, FAR = 1.8, {"side": .88, "front": .75}, .005, .012      # chosen: how many times as long an edge of the upper side may get, what is left at least of the arm's thickness when it comes up by either way, which share of a sleeve's places may lie under the skin, and metres that one may stand off it. An arm that rolls by nearly half a turn loses most, a third of the way down: there the joint that does not roll and those that do carry the skin together
DRAWN, STAYS = .004, .002      # metres, chosen: how far the chest 50 mm under the arm's joint rises at least with a shoulder bone raised by 25 degrees, and sinks with one lowered by as much, and how far it may 130 mm under it, where a bust stands out
BUST, LIFTED, FORM = [HIGH - .02, HIGH - .1], .012, .004      # its upper edge and its fold; metres, chosen: how far it rises at least with a shoulder bone raised by 25 degrees, and by how much one place of it may rise more than another over its fold
STEP = .12      # of a share, chosen: how much one joint may gain or lose from one millimetre to the next along an arm of two thirds the usual length
OUTWARDS = 25      # degrees that the feet point outwards
turned = lambda *t: pose.matrix(stances.turned(t))


def body(name, size, out, long, more=0, first=0, last=ROWS):
    """One tube from hand to hand: in the middle as high as a chest, from the arm's joint on an arm. The same point has the same number on every figure. size: how large; out, long: where the arm's joint is, and the upper arm's length, both before that."""
    t = np.linspace(-2, 2, 2 * ROWS + 1)      # 0 the middle, 1 the arm's joint, 2 the wrist
    t, a = t[np.abs(np.arange(-ROWS, ROWS + 1)) >= first] if first else t, np.arange(ACROSS) * 2 * np.pi / ACROSS
    t = t[np.abs(t) <= 2 * last / ROWS + 1e-9]
    sides = [t] if not first else [t[t < 0], t[t > 0]]
    points, faces = [], []
    for s in sides:
        start = len(points)
        for v in s:
            u = abs(v)
            x = np.sign(v) * (out * u if u < 1 else out + 1.98 * long * (u - 1))
            k = 1 - weights.smooth((u - .45) / .6)      # how much of it is chest
            points += [(x, (THICK + .03 * k + more) * np.sin(b), HIGH + (THICK + .03 * k + more) * np.cos(b) if np.cos(b) > 0 else HIGH + (THICK + .2 * k + more) * np.cos(b)) for b in a]
        faces += [[start + i * ACROSS + j, start + i * ACROSS + (j + 1) % ACROSS, start + (i + 1) * ACROSS + (j + 1) % ACROSS, start + (i + 1) * ACROSS + j] for i in range(len(s) - 1) for j in range(ACROSS)]
    solid(name, np.array(points) * size, faces)
    return np.array(points) * size, np.array(faces)


def solid(name, points, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(p) for p in points], [], faces)
    mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
    mesh.materials.append(bpy.data.materials.get(name) or bpy.data.materials.new(name))
    bpy.context.collection.objects.link(bpy.data.objects.new(name, mesh))


def rim(size):
    """The head's edge at the neck: higher before and behind than at the sides, and sloping."""
    a = np.linspace(0, 2 * np.pi, 24, False)
    return np.array([.038 * np.sin(a), -.042 * np.cos(a), 1.42 - .008 * np.cos(a) + .008 * np.cos(2 * a)]).T * size


def grid(rows, across, closed): return np.array([[i * across + j, i * across + (j + 1) % across, (i + 1) * across + (j + 1) % across, (i + 1) * across + j] for i in range(rows - 1) for j in range(across if closed else across - 1)])


def neck(size):
    """From the rim down, a row every 12 mm."""
    points, faces = np.vstack([rim(size) - (0, 0, .012 * size * k) for k in range(10)]), grid(10, 24, True)
    solid("Neck", points, faces)
    return points, faces


WAY = np.array([np.sin(np.radians(OUTWARDS)), -np.cos(np.radians(OUTWARDS)), 0])      # where the left foot points
def feet(size):
    """Two strips, five rows across each: two before the toes' joint, one at it, two behind it."""
    left = np.array([WAY * (.11 + s) + np.array([-WAY[1], WAY[0], 0]) * c + (.08, 0, .02) for s in (-.06, -.03, 0, .03, .06) for c in (-.04, -.02, 0, .02, .04)]) * size
    points, faces = np.vstack([left, left * [-1, 1, 1]]), np.vstack([grid(5, 5, False), grid(5, 5, False)[:, ::-1] + 25])
    solid("Feet", points, faces)
    return points, faces


def bones(size=1, out=OUT, long=LONG):
    b = {"hips": [None, [0, .9, 0]], "spine": ["hips", [0, 1, 0]], "chest": ["spine", [0, 1.1, 0]], "neck": ["chest", [0, 1.385, 0]], "head": ["neck", [0, 1.46, 0]],
         "leftUpperLeg": ["hips", [.08, .86, 0]], "leftLowerLeg": ["leftUpperLeg", [.08, .47, 0]], "leftFoot": ["leftLowerLeg", [.08, .08, 0]], "leftToes": ["leftFoot", [.08 + .11 * WAY[0], .02, -.11 * WAY[1]]],
         "leftShoulder": ["chest", [.02, HIGH + .02, 0]], "leftUpperArm": ["leftShoulder", [out, HIGH, 0]], "leftLowerArm": ["leftUpperArm", [out + long, HIGH, 0]], "leftHand": ["leftLowerArm", [out + 2 * long, HIGH, 0]]}
    return {k: [above, [size * v for v in at]] for k, (above, at) in b.items()}


def placed(of): return {**(left := {k: (above, Vector((x, -z, y))) for k, (above, (x, y, z)) in of.items()}), **{"right" + k[4:]: (above.replace("left", "right"), Vector((-v.x, v.y, v.z))) for k, (above, v) in left.items() if k.startswith("left")}}


class Figure(look.Vrm):
    """A finished file; its points in the order in which they were made."""
    def __init__(self, home, size=1, out=OUT, long=LONG, ring=True, bust=None):
        """ring: whether the head hands over its edge. bust: as in parts.json."""
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.size, self.joint, self.long = size, out * size, long * size
        self.made = {"Body": body("Body", size, out, long), "Sleeve": body("Sleeve", size, out, long, LOOSE, ROWS // 6, ROWS - 4), "Neck": neck(size), "Feet": feet(size)}
        os.mkdir(os.path.join(home, "out"))
        if ring: json.dump({"rings": [{"points": rim(size).tolist()}]}, open(os.path.join(home, "out/neck-ring.json"), "w"))
        solid("Head", np.array([(x, y, z) for z in (1.5, 1.6) for x, y in ((-.08, -.08), (.08, -.08), (.08, .08), (-.08, .08))]) * size, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        bpy.ops.export_scene.gltf(filepath=os.path.join(home, "all.glb"), export_format="GLB")
        json.dump({"name": "Made up", "authors": ["figurewright"], "source": "all.glb", "keep": ".", "face": "^Head", "edge": [[".", 0]], "unlit": "^$", "outline": [[".", 0, [0, 0, 0]]], "layers": {}, "shoulder": "fan", **({"bust": bust} if bust else {}), "bones": bones(size, out, long), "moves": [{"parts": "^Sleeve$", "with": "skin"}, {"parts": "^Feet$", "with": "place"}]}, open(os.path.join(home, "parts.json"), "w"))
        file = os.path.join(home, "made-up.vrm")
        r = subprocess.run([bpy.app.binary_path, "-b", "--factory-startup", "--python-exit-code", "1", "--python", os.path.join(HERE, "../tool/assemble.py"), "--", os.path.join(home, "parts.json"), file], capture_output=True, text=True)
        if r.returncode: sys.exit("FAULT the figure does not go together: " + (r.stdout + r.stderr)[-1500:])
        super().__init__(file)
        self.node = {n["name"]: i for i, n in enumerate(self.g["nodes"]) if "name" in n}
        self.place, self.row = {}, {}
        for i, p in self.parts:
            name = self.g["materials"][p["material"]]["name"]
            if name not in self.made: continue
            at = self.table(p["attributes"]["POSITION"])
            self.place[name] = [np.abs(at - q).sum(1).argmin() for q in self.made[name][0][:, [0, 2, 1]] * [1, 1, -1]]
            self.row[name] = i, p

    def moved(self, name, turns):
        i, p = self.row[name]
        h, at = self.held(i, p, pose.stand(self, turns)), self.table(p["attributes"]["POSITION"])
        return (np.einsum("pij,pj->pi", h[:, :3, :3], at) + h[:, :3, 3])[self.place[name]]

    def shares(self, name):
        """For each point, joint -> its share."""
        i, p = self.row[name]
        names = [self.g["nodes"][j]["name"] for j in self.g["skins"][self.g["nodes"][i]["skin"]]["joints"]]
        J, W = (self.table(p["attributes"][k])[self.place[name]] for k in ("JOINTS_0", "WEIGHTS_0"))
        return [{names[int(j)]: w / row.sum() for j, w in zip(js, row) if w > 0} for js, row in zip(J, W)]

    def goes(self):
        """How far each joint goes with the left arm, 0 to 1, when it is raised by 40 degrees."""
        now = pose.stand(self, {"leftUpperArm": turned(("z", 40))})
        return {n: np.degrees(np.arctan2(now[i][1, 0], now[i][0, 0])) / 40 for n, i in self.node.items()}

    def free(self):
        """As a program has it that knows no constraints."""
        self.kept = [n.get("extensions", {}).pop("VRMC_node_constraint", None) for n in self.g["nodes"]]
    def bound(self):
        for n, c in zip(self.g["nodes"], self.kept):
            if c: n["extensions"]["VRMC_node_constraint"] = c


def up(way, side="left"):
    """An arm raised to 80 degrees over level, the shoulder bone by 25 of them: by way of the side, or from hanging by way of the front, where it rolls by nearly half a turn."""
    s = 1 if side == "left" else -1
    lift, whole = turned(("z", 25 * s)), turned(("z", 80 * s)) if way == "side" else turned(("z", -80 * s), ("x", -160))
    return {side + "Shoulder": lift, side + "UpperArm": lift.T @ whole}


def cap(f): return (f.made["Body"][0][:, 2] > (HIGH + .04) * f.size) & (f.made["Body"][0][:, 0] > 0)      # the upper side, where the whole share is the fan's


def order(f):
    """Out along the cap a place goes more and more with the arm, and each is held by joints that stand next to each other among trunk, quarter, half, three quarters and arm."""
    goes, rows, P = f.goes(), f.shares("Body"), f.made["Body"][0]
    seen = [round(4 * goes[b]) / 4 if b != "leftSlope" else 0 for row in rows for b, w in row.items() if w > .5]
    if lacking := [s for s in SHARES if s not in seen]: yield f"no place is held by a joint that goes with the arm by {lacking}"
    on = np.flatnonzero(cap(f))
    for i in on[P[on, 0] > .84 * f.joint]:      # further in the cap runs out into the trunk
        g = [0 if b == "leftSlope" else goes[b] for b, w in rows[i].items() if w > EVEN]
        if max(g) - min(g) > .32:      # the slope of the shoulder moves a little too, and A with it
            yield f"at {np.round(P[i], 3)} joints that go with the arm by {min(g):.2f} and {max(g):.2f} are mixed"
            break
    for line in range(ACROSS):
        at = [i for i in on if i % ACROSS == line]
        s = [sum(w * (0 if b == "leftSlope" else goes[b]) for b, w in rows[i].items()) for i in at]
        if at and (min(np.diff(s)) < -EVEN or s[0] > .05 or P[at[-1], 0] > f.joint + .6 * f.long and s[-1] < .95): yield f"along the arm the skin goes with it by {np.round(s[::3], 2)}"; break


def whole(f):
    """Raised by either way no edge of the upper side is torn long, and the arm stays full from the joint to the elbow."""
    P, F = f.made["Body"]
    edges = np.unique(np.sort(np.vstack([F[:, [k, (k + 1) % 4]] for k in range(4)]), 1), axis=0)
    edges = edges[cap(f)[edges].all(1)]
    size = lambda p: np.linalg.norm(p[edges[:, 0]] - p[edges[:, 1]], axis=1)
    for way in ("side", "front"):
        now = f.moved("Body", up(way))
        longer = (size(now) / size(P)).max()
        thin = 1
        for r in range(ROWS, 2 * ROWS + 1):
            ring = slice(r * ACROSS, (r + 1) * ACROSS)
            if not f.joint - .001 < P[ring][0, 0] < f.joint + f.long: continue
            across = lambda p: min(np.linalg.norm(p[j] - p[(j + ACROSS // 2) % ACROSS]) for j in range(ACROSS))
            thin = min(thin, across(now[ring]) / across(P[ring]))
        f.said.append(f"by the {way} {longer:.2f} times as long, {thin:.2f} as thick")
        if longer > LONGER: yield f"by way of the {way} an edge gets {longer:.2f} times as long"
        if thin < THIN[way]: yield f"by way of the {way} the arm is only {thin:.2f} as thick"


def chest(f):
    """A shoulder that goes up or down alone takes chest and back along, less and less on the way down to a bust's height, where nothing moves."""
    P = f.made["Body"][0] / f.size
    for way, by in (("up", 1), ("down", -1)):
        goes = by * (f.moved("Body", {"leftShoulder": turned(("z", 25 * by))})[:, 1] / f.size - P[:, 2])
        for face, where in (("chest", P[:, 1] < -.02), ("back", P[:, 1] > .02)):
            on = where & (P[:, 0] * f.size > .3 * f.joint) & (P[:, 0] * f.size < .7 * f.joint)
            near, far = (goes[on & (np.abs(HIGH - P[:, 2] - low) < .015)] for low in (.05, .13))
            f.said.append(f"{face} {way} {1000 * near.mean():.1f} mm at 50 mm under the joint, {1000 * np.abs(far).max():.1f} at 130")
            if near.mean() < DRAWN: yield f"{face}, {way}: 50 mm under the joint it goes along by {1000 * near.mean():.1f} mm only"
            if np.abs(far).max() > STAYS: yield f"{face}, {way}: 130 mm under it it still moves by {1000 * np.abs(far).max():.1f} mm"


def bust(f):
    """With "bust" a breast rises whole when its shoulder does, the fold with it, and sinks so; the other one, the line between them, the back and what lies a hand's breadth under the fold stay. The arm alone does not move it."""
    P = f.made["Body"][0]
    for side, s in (("left", 1), ("right", -1)):
        x, high, front = s * P[:, 0], P[:, 2], P[:, 1] < -.05
        on = front & (x > .07) & (x < .11) & (high > BUST[1] - .012) & (high < BUST[0] - .04)
        if np.abs(high[on] - BUST[1]).min() > .005: yield "no place of the figure lies at the fold"
        still = (x < .004) | (P[:, 1] > .06) & (high < BUST[0] - .08) | (np.abs(x) < .12) & (high < BUST[1] - .132)
        if not (high[still] < BUST[1] - .132).any(): yield "no place of the figure lies under the ribs' passage"
        for way, by in (("up", 1), ("down", -1)):
            goes = f.moved("Body", {side + "Shoulder": turned(("z", 25 * by * s))}) - P[:, [0, 2, 1]] * [1, 1, -1]
            rises = by * goes[on, 1]
            f.said.append(f"{side} {way} by {1000 * rises.min():.0f} to {1000 * rises.max():.0f} mm")
            if rises.min() < LIFTED: yield f"{side}, {way}: a place of it goes along by {1000 * rises.min():.1f} mm only"
            if np.ptp(rises) > FORM: yield f"{side}, {way}: one place of it goes {1000 * np.ptp(rises):.1f} mm further than another"
            if (far := np.linalg.norm(goes[still], axis=1).max()) > STAYS: yield f"{side}, {way}: what should stay moves by {1000 * far:.1f} mm"
        if (far := np.linalg.norm(f.moved("Body", {side + "UpperArm": turned(("z", -80 * s))})[on] - (P[:, [0, 2, 1]] * [1, 1, -1])[on], axis=1).max()) > STAYS: yield f"the lowered {side} arm moves it by {1000 * far:.1f} mm"


def short():
    """A bust of little height goes up whole in its lower half all the same."""
    for top, fold in (BUST, (BUST[1] + .03, BUST[1])):
        share = weights.rises({"bust": [top, fold]}, placed(bones()), 1)
        if (least := min(share(Vector((.09, -.09, z))) for z in np.linspace(fold, (top + fold) / 2, 9))) < .99: yield f"of one {1000 * (top - fold):.0f} mm high only {least:.2f} goes along"


def ride():
    """What is fitted to the chest to push hair and cloth goes up with the breast that it fills, and only then."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    body("Body", 1, OUT, LONG)
    on = lambda S: chains.Chains(S, "", [bpy.data.objects["Body"]], placed(bones())).chest({"over": None, "count": 14})
    for bone, a, b, r in on({"bust": BUST}):
        mid = a if b is None else (a + b) / 2
        if (bone != "chest") != (BUST[1] - .02 < mid.z < BUST[0] and abs(mid.x) > .035 and mid.y - r < -.05) or bone != "chest" and (bone == "leftBust") != (mid.x > 0): yield f"one at {np.round(mid, 3)} goes with {bone}"
    if {c[0] for c in on({})} != {"chest"}: yield "without a bust one goes with something else than the chest"


def even(own):
    """Round a bust, where more than four joints have a share, none steps from one place to the next."""
    def four(*p):
        w = sorted(own(Vector(p)).items(), key=lambda t: -t[1])[:4]
        return {b: s / sum(s for _, s in w) for b, s in w}
    steps = ((four(x, y, z), four(x + dx, y, z + dz), (x, y, z)) for x in np.arange(.005, .17, .01) for y in (-.1, -.03, 0, .03) for z in np.arange(1, HIGH + .06, .005) for dx, dz in ((.0001, 0), (0, .0001)))
    most = max((max(abs(a.get(b, 0) - c.get(b, 0)) for b in {*a, *c}), at) for a, c, at in steps)
    if most[0] > STEP / 4: yield f"at {np.round(most[1], 3)} a share jumps by {most[0]:.2f}"


def seam(own):
    """Between neck and cap, where more than four joints have a share and a file keeps four, the head's share does not step from one place to the next. own: the shares at a place."""
    def head(*p):
        w = sorted(own(Vector(p)).items(), key=lambda t: -t[1])[:4]
        return dict(w).get("head", 0) / sum(s for _, s in w)
    most = max((abs(head(x, y, z) - head(x + dx, y, z + dz)), x, y, z) for x in np.arange(.03, .13, .005) for y in np.arange(-.05, .06, .025) for z in np.arange(HIGH, 1.44, .0025) for dx, dz in ((.0001, 0), (0, .0001)))
    if most[0] > STEP / 4: yield f"at {np.round(most[1:], 3)} the head's share jumps by {most[0]:.2f}"


def along(f):
    """A sleeve has the skin's joints, and keeps over it all round, at the armpit too. In the fold where an arm has rolled by nearly half a turn a few places sink in."""
    F = f.made["Body"][1].tolist()
    for side, s, way in (("left", 1, "side"), ("left", 1, "front"), ("right", -1, "side"), ("right", -1, "front")):
        skin, room = BVHTree.FromPolygons(f.moved("Body", up(way, side)).tolist(), F), []
        for q in f.moved("Sleeve", up(way, side)):
            at, out, _, far = skin.find_nearest(q)
            room.append(far if (Vector(q) - at).dot(out) * WOUND > 0 else -far)
        room = np.array(room)[f.made["Sleeve"][0][:, 0] * s > 0]
        sunk = (room < 0).mean()
        f.said.append(f"{side} by the {way} {100 * sunk:.1f} of 100 places sunk in, at most {1000 * room.max():.1f} mm off")
        if sunk > SUNK or room.max() > FAR: yield f"{side}, by way of the {way} {100 * sunk:.1f} of 100 places lie under the skin, others up to {1000 * room.max():.1f} mm off it, {1000 * LOOSE:.0f} at rest"
    if not any(b.startswith("leftShoulder") and b[-1] in "ABC" for row in f.shares("Sleeve") for b in row): yield "no joint of the fan carries it"


def with_arm(f):
    """Without the constraints all skin of the arm goes with the arm's bone, in one piece from a third of its length to the elbow's bend, and none of the sleeve stays behind."""
    f.free()
    for side, s in (("left", 1), ("right", -1)):
        for way in ("side", "front"):
            stood, rest = (pose.stand(f, t)[f.node[side + "UpperArm"]] for t in (up(way, side), {}))
            m = stood @ np.linalg.inv(rest)
            for name in ("Body", "Sleeve"):
                P = f.made[name][0]
                x = s * P[:, 0]
                on = (x > f.joint + .35 * f.long) & (x < f.joint + .78 * f.long)
                far = np.linalg.norm(f.moved(name, up(way, side)) - (P[:, [0, 2, 1]] * [1, 1, -1] @ m[:3, :3].T + m[:3, 3]), axis=1)[on].max()
                if far > STILL: yield f"{name}, {side}, by way of the {way}: skin stays {1000 * far:.0f} mm behind the arm"
    f.bound()


def turns_back(f):
    """What carries the fan is brought back from the arm to the shoulder's own bearing, also where the arm has rolled by exactly half a turn."""
    for name, t in {"side": up("side"), "front": up("front"), "straight up by the front": {"leftUpperArm": turned(("z", -90), ("x", -180))}, "across": {"leftUpperArm": turned(("y", -120))}, "hanging and rolled": {"leftUpperArm": turned(("z", -85), ("y", 80))}}.items():
        stood = pose.stand(f, t)
        a, b = (stood[f.node[n]][:3, :3] for n in ("leftSteadyC", "leftShoulder"))
        if (off := np.degrees(np.arccos(np.clip((np.trace(a.T @ b) - 1) / 2, -1, 1)))) > .05: yield f"{name}: {off:.1f} degrees off"


def in_proportion(f, large, other):
    """1.3 times as large, and with other shoulders and arms: on the cap from .84 of the way to the joint, where the trunk has no more share, and on the arm every point has the same shares, and the large one stands as the small one does."""
    P = f.made["Body"][0]
    u = np.abs(np.repeat(np.linspace(-2, 2, 2 * ROWS + 1), ACROSS))
    for name, g, on in (("the large figure", large, u < 9), ("the one with other arms", other, ((P[:, 2] > HIGH + .04) & (u > .84) | (u > 1.3)) & (u < 1.9))):
        far = max((max(abs(a.get(b, 0) - c.get(b, 0)) for b in {*a, *c}), i) for i, (a, c) in enumerate(zip(f.shares("Body"), g.shares("Body"))) if on[i])
        if far[0] > EVEN: yield f"{name} has other shares, by {far[0]:.3f} at {np.round(P[far[1]], 3)}"
    for way in ("side", "front"):
        if (off := np.linalg.norm(large.moved("Body", up(way)) / large.size - f.moved("Body", up(way)), axis=1).max()) > 4 * STILL: yield f"by way of the {way} the large figure stands {1000 * off:.2f} mm otherwise"


def neck_and_toes(f):
    """In the file the neck is wholly with the head at the head's edge, whatever its shape, and a hand's breadth under it not at all; the toes go with their joint, in one line square to the foot."""
    rows = f.shares("Neck")
    if (least := min(r.get("head", 0) for r in rows[:24])) < .999: yield f"at the head's edge the neck has only {least:.3f} of the head"
    if any({"head", "neck"} & r.keys() for r in rows[7 * 24:]): yield "the neck reaches further down"
    for side, rows in zip(("left", "right"), np.split(np.array(f.shares("Feet"), object), 2)):
        toes = np.array([r.get(side + "Toes", 0) for r in rows]).reshape(5, 5)
        if np.abs(toes - np.array([0, 0, .5, 1, 1])[:, None]).max() > .01: yield f"the {side} toes have {np.round(toes, 2).tolist()} of the rows from behind"


def same_skin():
    """A piece called Neck moves as the skin does, with the head's edge and without."""
    for ring in (rim(1), None):
        own = weights.field({"shoulder": "fan"}, placed(bones()), 1.46 / 1.335, ring)[0]
        if any(own("Neck")(Vector(p)) != own("Body")(Vector(p)) for p in rim(1) - (0, 0, .03)): yield "a neck of its own moves otherwise than the skin"
        if own("Body")(Vector((0, -.04, 1.46))).get("head", 0) < .999: yield "over the edge it is not wholly with the head"


def broad_neck():
    """Without a ring file the skin goes wholly with the head from the edge up, also on a neck half as broad as the shoulders; under it the cap of the shoulder stays out."""
    at = placed(bones())
    own = weights.field({"shoulder": "fan"}, at, 1)[0]("Body")
    edge = at["neck"][1].lerp(at["head"][1], .53).z
    for a in np.linspace(0, 2 * np.pi, 12, False):
        for r in (.035, .05, .065):
            if (has := min(own(Vector((r * np.sin(a), r * np.cos(a), edge + h))).get("head", 0) for h in (0, .01, .04))) < .999: yield f"{r} from the middle the head has {has:.2f}"; return
    if {"head", "neck"} & own(Vector((OUT, 0, edge + .02))).keys(): yield "a high shoulder goes with the head"


def ribs():
    """What "before_ribs" takes from arm and shoulder reaches the chest in full, all through its passage too: as much of every joint is left as without the fan."""
    R = [.02, .05, .01]
    bare = {"bare_shoulder": weights.FAN["bare_shoulder"]}
    fan, kept, plain, held = (weights.field(S, placed(bones()), 1)[0]("Body") for S in ({"shoulder": "fan"}, {"shoulder": "fan", "before_ribs": R}, bare, {**bare, "before_ribs": R}))
    trunk = lambda w: sum(w.get(b, 0) for b in ("chest", "spine", "hips"))
    between = 0
    for p in (Vector((x, y, z)) for x in np.arange(.1, .21, .01) for y in np.arange(-.08, 0, .005) for z in np.arange(1.24, 1.31, .005)):
        a, b = trunk(plain(p)), trunk(held(p))
        if a > .98: continue
        stay = (1 - b) / (1 - a)
        between += .1 < stay < .9
        there, now = fan(p), kept(p)
        if (off := max(abs(now.get(j, 0) - s * stay) for j, s in there.items() if j not in ("chest", "spine", "hips"))) > EVEN: yield f"at {np.round(p, 3)} a joint keeps {off:.2f} more or less than the {stay:.2f} that it is left"; return
    if between < 50: yield "the passage was not looked at"


def nothing_left():
    """Of a thick arm, a low one and a short one nothing stays with the trunk from where the fan ends, and no joint's share jumps on the way there, nor further down where a hem may hang."""
    for name, long, low, thick in (("a thick, low arm", .32, np.tan(np.radians(4.8)), .07), ("a short, thick arm", .16, 0, .12)):
        at = bones(1, OUT, long)
        for b, k in (("leftLowerArm", 1), ("leftHand", 2)): at[b][1][1] -= k * low * long
        own = weights.field({"shoulder": "fan"}, placed(at), 1)[0]
        for piece in ("Body", "Hand_L"):
            trunk = max((sum(w for b, w in own(piece)(Vector((x, 0, HIGH - low * (x - OUT) - thick))).items() if not b.startswith(("leftArm", "leftUpper", "leftLower", "leftHand"))), x) for x in np.arange(OUT + .79 * long, OUT + 2.1 * long, .004))
            if trunk[0] > EVEN: yield f"{name}, {piece}: {trunk[0]:.2f} stays with the trunk {trunk[1]:.2f} from the middle"
        for z in np.arange(HIGH - .28, HIGH + .05, .01):
            line = [own("Body")(Vector((x, 0, z))) for x in np.arange(OUT, OUT + 1.2 * long, .001)]
            if (most := max(abs(a.get(b, 0) - c.get(b, 0)) for a, c in zip(line, line[1:]) for b in {*a, *c})) > STEP: yield f"{name}: {most:.2f} of a share jumps within a millimetre, {HIGH - z:.2f} under the joint"; break


def elbow(f):
    """Bent by 120 degrees, the skin behind the elbow stands as far from the joint as at rest, half-way between both bones."""
    P = f.made["Body"][0]
    joint = np.array([f.joint + f.long, HIGH, 0])
    i = np.linalg.norm(P[:, [0, 2, 1]] * [1, 1, -1] - (joint - (0, 0, THICK)), axis=1).argmin()
    off = np.linalg.norm(f.moved("Body", {"leftLowerArm": turned(("y", -120))})[i] - joint - turned(("y", -60)) @ (P[i, [0, 2, 1]] * [1, 1, -1] - joint)) / THICK
    if off > .1: yield f"its point lies {off:.2f} of the arm's thickness beside its place"


def both_sides(f):
    """With the constraints the right arm stands as the left one does, in the mirror."""
    there = np.arange(len(f.made["Body"][0])).reshape(-1, ACROSS)[::-1].ravel()
    for how, stance in (("up by the side", lambda side: up("side", side)), ("up by the front", lambda side: up("front", side)), ("with the elbow bent", lambda side: {side + "LowerArm": turned(("y", -120 if side == "left" else 120))}), ("with the hand rolled", lambda side: {side + "Hand": turned(("x", 80))})):
        left, right = (f.moved("Body", stance(side)) for side in ("left", "right"))
        if (off := np.linalg.norm(right[there] * [-1, 1, 1] - left, axis=1).max()) > 4 * STILL: yield f"{how} it stands {1000 * off:.1f} mm otherwise"


def refused():
    """What contradicts the word, and what the fan cannot do without."""
    at = bones()
    hanging = {**at, "leftLowerArm": ["leftUpperArm", [OUT + .2, HIGH - .1, 0]]}
    straight = {**at, "leftUpperArm": ["chest", at["leftUpperArm"][1]]}
    ahead = {**at, "leftHand": ["leftLowerArm", [OUT + LONG, HIGH, LONG]]}
    level = {**at, "head": ["neck", [0, 1.385, .07]]}
    for what, S, of in (("another word", {"shoulder": "fans"}, at), *((f'"{k}" beside it', {"shoulder": "fan", k: v}, at) for k, v in (("elbow", [.04, .02]), ("armpit", [.07, .15, .11]), ("armpit_under", .05), ("bare_shoulder", weights.FAN["bare_shoulder"]))), ("an arm that hangs", {"shoulder": "fan"}, hanging), ("a forearm that points ahead", {"shoulder": "fan"}, ahead), ("an arm without its shoulder bone", {"shoulder": "fan"}, straight), ("a head no higher than its neck", {"shoulder": "fan"}, level), *((f"a bust of {v}", {"shoulder": "fan", "bust": v}, at) for v in ([1.2], [1.1, 1.2], [1.4, 1.2], ["1.27", "1.16"], [True, True], True, False)), ("a bust without the fan", {"bust": BUST}, at)):
        try: weights.fan(S, placed(of), 1)
        except SystemExit as e:
            if not str(e).startswith("WEIGHTS"): yield f"{what}: {e}"
        else: yield f"{what} passes"


def hung_from_shoulder(f):
    """Planted: as a fan is hung when nobody thinks of programs without constraints."""
    for side in ("left", "right"):
        a, b = f.node[side + "SteadyC"], f.node[side + "Shoulder"]
        here = f.worlds()
        for n in f.g["nodes"][a].pop("children"):
            f.g["nodes"][n]["translation"] = (here[n][:3, 3] - here[b][:3, 3]).tolist()
            f.g["nodes"][b]["children"].append(n)
            f.above[n] = b


def wrong_order(f):
    """Planted: a quarter and three quarters change places."""
    for side in ("left", "right"):
        a, c = (f.g["nodes"][f.node[side + "Shoulder" + k]]["extensions"]["VRMC_node_constraint"]["constraint"]["aim"] for k in "AC")
        a["weight"], c["weight"] = c["weight"], a["weight"]


def given(f, name, bone, on, instead=None):
    """Planted: points of a piece go wholly with one bone, or only what another had of them."""
    i, p = f.row[name]
    joints = f.g["skins"][f.g["nodes"][i]["skin"]]["joints"]
    J = f.table(p["attributes"]["JOINTS_0"])
    J[on(f.table(p["attributes"]["POSITION"]))[:, None] & (J == joints.index(f.node[instead]) if instead else np.ones_like(J, bool))] = joints.index(f.node[bone])


bad = 0
def answer(question, faults, said=()):
    global bad
    faults = list(faults)
    bad += bool(faults)
    print("FAULT" if faults else "OK", question + (f" ({'; '.join(said)})" if said else "") + (": " + ", ".join(faults) if faults else ""))


with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b, tempfile.TemporaryDirectory() as c, tempfile.TemporaryDirectory() as d:
    f, large, other, full = Figure(a), Figure(b, 1.3), Figure(c, 1, .165, .29, ring=False), Figure(d, bust=BUST)
    for question, check in (("the skin lies in the order trunk, quarter, half, three quarters, arm", order), ("with the arm up no place is wrung or torn", whole), ("a rising shoulder draws the chest up over a long way", chest), ("a sleeve goes with the skin", along), ("without the constraints the arm's skin goes with the arm", with_arm), ("the fan is brought back to the shoulder's bearing", turns_back), ("a bent elbow keeps its point", elbow), ("the right arm stands as the left one", both_sides), ("neck and toes go with their joints", neck_and_toes)):
        f.said = []
        answer(question, check(f), f.said)
    full.said = []
    answer("a bust rises whole with its shoulder", bust(full), full.said)
    answer("a low one too", short())
    answer("what pushes hair off it goes along", ride())
    answer("round it the shares run out evenly", even(weights.field({"shoulder": "fan", "bust": BUST}, placed(bones()), 1.46 / 1.335, rim(1))[0]("Body")))
    answer("a larger figure and one with other arms give the same picture", in_proportion(f, large, other))
    answer("a neck of its own goes with the skin", same_skin())
    answer("thick, low and short arms leave nothing with the trunk", nothing_left())
    answer("before_ribs keeps the bust with the chest, in its passage too", ribs())
    for what, ring in (("its ring", rim(1)), ("no ring", None)): answer(f"from the neck to the cap the head's share runs out evenly, with {what}", seam(weights.field({"shoulder": "fan"}, placed(bones()), 1.46 / 1.335, ring)[0]("Body")))
    answer("a broad neck without a ring file goes with the head", broad_neck())
    answer("what contradicts the fan is refused", refused())
    found = lambda what, faults: answer(f"planted, {what}: found", [] if [*faults] else ["it was not found"])
    found("a head that hands over no edge", (w for w in neck_and_toes(other) if "edge" in w))
    given(f, "Feet", "leftFoot", lambda P: P[:, 0] > 0, "leftToes")
    found("toes that stay with the foot", (w for w in neck_and_toes(f) if "left toes" in w))
    hung_from_shoulder(large)
    answer("planted, a fan hung from the shoulder bone: found without the constraints", [] if [*with_arm(large)] else ["it was not found"])
    answer("and only there, since with them it stands the same", [*in_proportion(f, large, other), *both_sides(large)])
    answer("the one with other arms lies in that order too", order(other))
    wrong_order(other)
    answer("planted, shares in the wrong order: found", [] if [*order(other)] else ["it was not found"])
    large.g["nodes"][large.node["rightArmRollB"]]["extensions"]["VRMC_node_constraint"]["constraint"]["roll"]["weight"] = 0
    found("a joint of the right arm that does not roll", both_sides(large))
    given(f, "Body", "leftShoulder", lambda P: np.abs(HIGH - .13 - P[:, 1]) < .015, "chest")
    found("a bust that sinks with the shoulder", (w for w in chest(f) if "chest, down: 130" in w))
    given(f, "Body", "chest", lambda P: (P[:, 1] < HIGH) & (P[:, 2] < 0), "leftShoulder")
    found("a back that stays behind when the shoulder rises", (w for w in chest(f) if "back, up: 50" in w))
    given(f, "Body", "chest", lambda P: P[:, 1] < HIGH, "leftShoulder")
    found("a chest that stays behind then", (w for w in chest(f) if "chest, up: 50" in w))
    f.g["nodes"][f.node["leftShoulderC"]]["extensions"]["VRMC_node_constraint"]["constraint"]["aim"]["weight"] = .5
    found("an upper side that lags behind the underside", (w for w in whole(f) if "by way of the side the arm" in w))
    large.said, stands = [], large.moved
    def sunk(name, turns):
        p, ring = stands(name, turns), slice(ROWS // 2 * 3 * ACROSS, (ROWS // 2 * 3 + 1) * ACROSS)
        p[ring] = p[ring].mean(0) + (p[ring] - p[ring].mean(0)) * .57
        return p
    large.moved = sunk
    found("an arm that is pinched at the joint itself", (w for w in whole(large) if "as thick" in w))
    found("a head's share that ends at once", seam(lambda p: {"head": .1, "chest": .9} if p.x < .0701 else {"chest": 1}))
    given(full, "Body", "chest", lambda P: P[:, 1] < BUST[1] + .004, "rightBust")
    found("a fold that stays when the bust rises", (w for w in bust(full) if "right, up: a place" in w))
    found("a share of the bust that ends at once", even(lambda p: {"leftBust": .1, "chest": .9} if p.x < .04505 else {"chest": 1}))
    given(f, "Sleeve", "leftUpperArm", lambda P: P[:, 0] > f.joint)      # as with weights of its own
    found("a sleeve without the fan", along(f))
    given(f, "Body", "leftUpperArm", lambda P: np.abs(P[:, 0] - f.joint - f.long) < .01)
    found("an elbow's point that stays with the upper arm", elbow(f))
sys.exit(bad > 0)
