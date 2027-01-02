"""Does "shoulder": "fan" in parts.json carry the skin of a shoulder, and a sleeve on it, when the arm goes up, and does it let go cleanly where a program knows no constraints? Puts a made-up figure together with tool/assemble.py and moves the file that comes out.

    blender -b --factory-startup --python-exit-code 1 --python check/fan.py

How far each joint goes with the arm is measured by moving the arm, not taken from its name. OK or FAULT for each question; with a fault it ends with 1. Two faults are planted in a finished file, a fan that hangs from the shoulder bone and one whose shares are in the wrong order: a question that does not find its own is a fault too."""
import json, os, subprocess, sys, tempfile
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "../tool")]
import look, pose, stances, weights

OUT, LONG, HIGH, THICK, LOOSE = .14, .23, 1.3, .045, .006      # the arm's joint from the middle, the upper arm, the joint's height, half an arm, a sleeve's room
ROWS, ACROSS = 96, 32      # rings from the middle to the wrist, points round each
SHARES = (0, .25, .5, .75, 1)
STILL = 5e-5      # metres that rounding makes in a file and in the constraints
EVEN = .004      # of a share: what the writer's rounding and the smallest shares, which it leaves out, may take
WOUND = -1      # the tube is wound inwards
LONGER, THIN, SUNK, FAR = 1.8, .6, .005, .012      # chosen: how many times as long an edge of the upper side may get, what is left at least of the arm's thickness, which share of a sleeve's places may lie under the skin, and metres that one may stand off it. An arm that rolls by nearly half a turn loses most, .68, a third of the way down: there the joint that does not roll and those that do carry the skin together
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


def bones(size=1, out=OUT, long=LONG):
    b = {"hips": [None, [0, .9, 0]], "spine": ["hips", [0, 1, 0]], "chest": ["spine", [0, 1.1, 0]], "neck": ["chest", [0, 1.385, 0]], "head": ["neck", [0, 1.46, 0]],
         "leftUpperLeg": ["hips", [.08, .86, 0]], "leftLowerLeg": ["leftUpperLeg", [.08, .47, 0]], "leftFoot": ["leftLowerLeg", [.08, .08, 0]], "leftToes": ["leftFoot", [.08, .02, .11]],
         "leftShoulder": ["chest", [.02, HIGH + .02, 0]], "leftUpperArm": ["leftShoulder", [out, HIGH, 0]], "leftLowerArm": ["leftUpperArm", [out + long, HIGH, 0]], "leftHand": ["leftLowerArm", [out + 2 * long, HIGH, 0]]}
    return {k: [above, [size * v for v in at]] for k, (above, at) in b.items()}


def placed(of): return {**(left := {k: (above, Vector((x, -z, y))) for k, (above, (x, y, z)) in of.items()}), **{"right" + k[4:]: (above.replace("left", "right"), Vector((-v.x, v.y, v.z))) for k, (above, v) in left.items() if k.startswith("left")}}


class Figure(look.Vrm):
    """A finished file; its points in the order in which they were made."""
    def __init__(self, home, size=1, out=OUT, long=LONG):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.size, self.joint, self.long = size, out * size, long * size
        self.made = {"Body": body("Body", size, out, long), "Sleeve": body("Sleeve", size, out, long, LOOSE, ROWS // 6, ROWS - 4)}
        solid("Head", np.array([(x, y, z) for z in (1.5, 1.6) for x, y in ((-.08, -.08), (.08, -.08), (.08, .08), (-.08, .08))]) * size, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        bpy.ops.export_scene.gltf(filepath=os.path.join(home, "all.glb"), export_format="GLB")
        json.dump({"name": "Made up", "authors": ["figurewright"], "source": "all.glb", "keep": ".", "face": "^Head", "edge": [[".", 0]], "unlit": "^$", "outline": [[".", 0, [0, 0, 0]]], "layers": {}, "shoulder": "fan", "bones": bones(size, out, long), "moves": [{"parts": "^Sleeve$", "with": "skin"}]}, open(os.path.join(home, "parts.json"), "w"))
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
            if not f.joint + .1 * f.long < P[ring][0, 0] < f.joint + f.long: continue
            across = lambda p: min(np.linalg.norm(p[j] - p[(j + ACROSS // 2) % ACROSS]) for j in range(ACROSS))
            thin = min(thin, across(now[ring]) / across(P[ring]))
        f.said.append(f"by the {way} {longer:.2f} times as long, {thin:.2f} as thick")
        if longer > LONGER: yield f"by way of the {way} an edge gets {longer:.2f} times as long"
        if thin < THIN: yield f"by way of the {way} the arm is only {thin:.2f} as thick"


def along(f):
    """A sleeve has the skin's joints, and keeps over it all round, at the armpit too. In the fold where an arm has rolled by nearly half a turn a few places sink in."""
    F = f.made["Body"][1].tolist()
    for way in ("side", "front"):
        skin, room = BVHTree.FromPolygons(f.moved("Body", up(way)).tolist(), F), []
        for q in f.moved("Sleeve", up(way)):
            at, out, _, far = skin.find_nearest(q)
            room.append(far if (Vector(q) - at).dot(out) * WOUND > 0 else -far)
        room = np.array(room)[f.made["Sleeve"][0][:, 0] > 0]
        sunk = (room < 0).mean()
        f.said.append(f"by the {way} {100 * sunk:.1f} of 100 places sunk in, at most {1000 * room.max():.1f} mm off")
        if sunk > SUNK or room.max() > FAR: yield f"by way of the {way} {100 * sunk:.1f} of 100 places lie under the skin, others up to {1000 * room.max():.1f} mm off it, {1000 * LOOSE:.0f} at rest"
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


def head_and_feet():
    """At the head's edge the neck is wholly with the head, a hand's breadth under it not at all; the toes go with their joint. A piece called Neck moves as the skin does."""
    at, U = placed(bones()), 1.46 / 1.335
    edge = np.array([(.04 * np.sin(a), -.04 * np.cos(a) + .003, 1.42 - .2 * .04 * np.cos(a)) for a in np.linspace(0, 2 * np.pi, 24, False)])
    for ring in (edge, None):
        own = weights.field({"shoulder": "fan"}, at, U, ring)[0]
        f = own("Body")
        if ring is not None and min(f(Vector(p)).get("head", 0) for p in ring) < .999: yield "the neck's upper edge is not wholly with the head"
        if f(Vector((0, -.04, 1.46))).get("head", 0) < .999 or {"head", "neck"} & f(Vector((0, -.04, 1.32))).keys(): yield "the neck begins or ends elsewhere"
        if any(own("Neck")(Vector(p)) != f(Vector(p)) for p in edge - (0, 0, .03)): yield "a neck of its own moves otherwise than the skin"
    toes = [f(Vector((.08, y, .03))).get("leftToes", 0) for y in (0, -.11, -.15)]
    if np.abs(np.subtract(toes, (0, .5, 1))).max() > .001: yield f"the toes have {toes} of the foot, the joint and the tip"


def elbow(f):
    """Bent by 120 degrees, the skin behind the elbow keeps its distance from the joint."""
    P = f.made["Body"][0]
    joint = np.array([f.joint + f.long, HIGH, 0])
    i = np.linalg.norm(P[:, [0, 2, 1]] * [1, 1, -1] - (joint - (0, 0, THICK)), axis=1).argmin()
    if (keeps := np.linalg.norm(f.moved("Body", {"leftLowerArm": turned(("y", -120))})[i] - joint) / THICK) < .9: yield f"it keeps {keeps:.2f} of it"


def refused():
    """What contradicts the word, and what the fan cannot do without."""
    at = bones()
    hanging = {**at, "leftLowerArm": ["leftUpperArm", [OUT + .2, HIGH - .1, 0]]}
    straight = {**at, "leftUpperArm": ["chest", at["leftUpperArm"][1]]}
    for what, S, of in (("another word", {"shoulder": "fans"}, at), *((f'"{k}" beside it', {"shoulder": "fan", k: v}, at) for k, v in (("elbow", [.04, .02]), ("armpit", [.07, .15, .11]), ("armpit_under", .05), ("bare_shoulder", weights.FAN["bare_shoulder"]))), ("an arm that hangs", {"shoulder": "fan"}, hanging), ("an arm without its shoulder bone", {"shoulder": "fan"}, straight)):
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


def stiff_sleeve(f):
    """Planted: a sleeve that goes with the arm's bone alone from the joint on, as with weights of its own."""
    i, p = f.row["Sleeve"]
    joints = f.g["skins"][f.g["nodes"][i]["skin"]]["joints"]
    on = f.table(p["attributes"]["POSITION"])[:, 0] > f.joint
    f.table(p["attributes"]["JOINTS_0"])[on] = joints.index(f.node["leftUpperArm"])


bad = 0
def answer(question, faults, said=()):
    global bad
    faults = list(faults)
    bad += bool(faults)
    print("FAULT" if faults else "OK", question + (f" ({'; '.join(said)})" if said else "") + (": " + ", ".join(faults) if faults else ""))


with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b, tempfile.TemporaryDirectory() as c:
    f, large, other = Figure(a), Figure(b, 1.3), Figure(c, 1, .165, .29)
    for question, check in (("the skin lies in the order trunk, quarter, half, three quarters, arm", order), ("with the arm up no place is wrung or torn", whole), ("a sleeve goes with the skin", along), ("without the constraints the arm's skin goes with the arm", with_arm), ("the fan is brought back to the shoulder's bearing", turns_back), ("a bent elbow keeps its point", elbow)):
        f.said = []
        answer(question, check(f), f.said)
    answer("a larger figure and one with other arms give the same picture", in_proportion(f, large, other))
    answer("neck and toes go with their joints", head_and_feet())
    answer("what contradicts the fan is refused", refused())
    stiff_sleeve(f)
    answer("planted, a sleeve without the fan: found", [] if [*along(f)] else ["it was not found"])
    hung_from_shoulder(large)
    answer("planted, a fan hung from the shoulder bone: found without the constraints", [] if [*with_arm(large)] else ["it was not found"])
    answer("and only there, since with them it stands the same", in_proportion(f, large, other))
    answer("the one with other arms lies in that order too", order(other))
    wrong_order(other)
    answer("planted, shares in the wrong order: found", [] if [*order(other)] else ["it was not found"])
sys.exit(bad > 0)
