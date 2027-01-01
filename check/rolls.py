"""Does the skin of an arm turn gradually when the hand or the forearm rolls, does what is on the arm go along, and does a bent elbow keep its point? Puts a made-up figure together with tool/assemble.py and moves the file that comes out.

    blender -b --factory-startup --python-exit-code 1 --python check/rolls.py

What is expected is worked out from the arm's own measures, not from the tool. OK or FAULT for each question; with a fault it ends with 1."""
import json, os, subprocess, sys, tempfile
import bpy
import mathutils
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "../tool")]
import look, pose, trim, weights

SHOULDER, ELBOW, WRIST, HIGH, THICK = .16, .4, .62, 1.3, .04
RING, CHARM = .34, .55      # places along the arm: a stiff ring on the upper one, and what hangs from the lower one
ROLL = 90      # degrees that hand and forearm are rolled by
FULL = .93      # chosen: what is left of the arm's thickness at its thinnest. Where all of the roll sits at one place, .71 is left
BESIDE = 25      # degrees, chosen: how far the ring may turn against the skin under it
BENT = 150      # degrees that the elbow is bent by
POINT, LOST = .9, .5      # chosen: how far the skin behind the elbow stays from the joint, as a share of its distance at rest. With "elbow" it keeps all of it, without it .26 is left
CROWDED = [.35, .11, .05]
STILL = 2e-5      # metres that rounding makes in a file


def tube(name, a, b, r, rows=60, across=24, slope=0):
    """Along x, sinking by slope for each metre."""
    x, t = np.linspace(a, b, rows), np.arange(across) * 2 * np.pi / across
    points = [(p, r * np.sin(k), HIGH + r * np.cos(k) - slope * (abs(p) - SHOULDER)) for p in x for k in t]
    faces = [[i * across + j, i * across + (j + 1) % across, (i + 1) * across + (j + 1) % across, (i + 1) * across + j][::1 if a < b else -1] for i in range(rows - 1) for j in range(across)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    mesh.materials.append(bpy.data.materials.get("skin") or bpy.data.materials.new("skin"))
    o = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(o)
    return o


def figure(home, slope=0, crowded=False, elbow=None):
    """The file that the tool makes, and what it said. crowded: the trunk's bones reach so far into the arm that more than four move a point."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    arms = [tube("Body", s * SHOULDER, s * .7, THICK, slope=slope) for s in (1, -1)]
    with bpy.context.temp_override(active_object=arms[0], selected_editable_objects=arms, selected_objects=arms): bpy.ops.object.join()
    arms[0].name = "Body"
    tube("Ring", -RING + .01, -RING - .01, THICK + .005, rows=3)
    tube("Buckle", -.349, -.363, THICK + .012, rows=2)      # on the ring's edge: by itself it would go to the next joint
    tube("Sleeve", SHOULDER + .02, WRIST - .01, THICK + .006)
    charm = tube("Charm", CHARM - .005, CHARM + .005, .004, rows=2)
    for v in charm.data.vertices: v.co.z = HIGH - THICK - .024 + 6 * (v.co.z - HIGH)      # drawn out downwards, from the arm on
    head = tube("Head", -.08, .08, .08, rows=8)      # the reader of the file asks for one
    for v in head.data.vertices: v.co.z += .2
    bpy.ops.export_scene.gltf(filepath=os.path.join(home, "all.glb"), export_format="GLB")
    down = lambda x: HIGH - slope * (x - SHOULDER)
    bones = {"hips": [None, [0, .9, 0]], "spine": ["hips", [0, 1, 0]], "chest": ["spine", [0, HIGH if crowded else 1.15, 0]], "neck": ["chest", [0, 1.35, 0]], "head": ["neck", [0, 1.42, 0]],
             "leftUpperLeg": ["hips", [.08, .86, 0]], "leftLowerLeg": ["leftUpperLeg", [.08, .47, 0]], "leftFoot": ["leftLowerLeg", [.08, .08, 0]],
             "leftUpperArm": ["chest", [SHOULDER, HIGH, 0]], "leftLowerArm": ["leftUpperArm", [ELBOW, down(ELBOW), 0]], "leftHand": ["leftLowerArm", [WRIST, down(WRIST), 0]]}
    moves = [{"parts": "^(Ring|Buckle)$", "with": "rightUpperArm"}, {"parts": "^Sleeve$", "with": "skin"}, {"parts": "^Charm$", "hang": {"name": "Charm", "from": "leftLowerArm", "joints": 3, "pushed_by": [], "pull": 1, "gravity": 1, "drag": .5}}]
    json.dump({"name": "Made up", "authors": ["figurewright"], "source": "all.glb", "keep": ".", "face": "^Head", "edge": [[".", 0]], "unlit": "^$", "outline": [[".", 0, [0, 0, 0]]], "layers": {}, "bones": bones, "moves": moves, **({"armpit": CROWDED} if crowded else {}), **({"elbow": elbow} if elbow else {})}, open(os.path.join(home, "parts.json"), "w"))
    file = os.path.join(home, "made-up.vrm")
    r = subprocess.run([bpy.app.binary_path, "-b", "--factory-startup", "--python-exit-code", "1", "--python", os.path.join(HERE, "../tool/assemble.py"), "--", os.path.join(home, "parts.json"), file], capture_output=True, text=True)
    if r.returncode: sys.exit("FAULT the figure does not go together: " + (r.stdout + r.stderr)[-1500:])
    return file, r.stdout


def about_y(degrees):
    c, s = np.cos(np.radians(degrees)), np.sin(np.radians(degrees))
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def about_x(degrees):
    c, s = np.cos(np.radians(degrees)), np.sin(np.radians(degrees))
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


class Moved:
    """The points of each side's arm and of what is on it, at rest and with some bones turned."""
    def __init__(self, vrm, turns={}):
        self.rest, self.now = [], []
        stood = pose.stand(vrm, turns)
        for i, p in vrm.parts:
            at = vrm.table(p["attributes"]["POSITION"]).astype(float)
            h = vrm.held(i, p, stood)
            self.rest.append(at)
            self.now.append(np.einsum("pij,pj->pi", h[:, :3, :3], at) + h[:, :3, 3])
        self.rest, self.now = np.vstack(self.rest), np.vstack(self.now)

    def ring(self, x, thick):
        """The points of a tube at a place along it: how thick it is there (the thinnest), and how far it has turned about x."""
        away = np.hypot(self.rest[:, 1] - HIGH, self.rest[:, 2])
        near = np.abs(away - thick) < 1e-4
        if not near.any(): raise RuntimeError(f"nothing is {thick} from the arm's middle")
        near &= np.abs(self.rest[:, 0] - x) < np.abs(self.rest[near, 0] - x).min() + 1e-4
        a, b = self.rest[near][:, 1:] - (HIGH, 0), self.now[near][:, 1:] - (HIGH, 0)
        turned = np.degrees(np.arctan2((a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum(), (a * b).sum()))
        return np.hypot(*b.T).min() / thick, turned


def gradually(vrm):
    """The roll grows from joint to joint, a third of the way along it is far from done, and the arm stays full."""
    for side, way in (("left", 1), ("right", -1)):
        for bone, end, a, b in (("UpperArm", "LowerArm", SHOULDER, ELBOW), ("LowerArm", "Hand", ELBOW, WRIST)):
            now = Moved(vrm, {side + end: about_x(ROLL)})
            along = [now.ring(way * (a + (b - a) * k), THICK) for k in (.1, .3, .5, .7, .9)]
            thin, turned = min(t for t, _ in along), [r for _, r in along]
            if thin < FULL: yield f"{side}{bone} is only {thin:.2f} as thick as at rest"
            if np.any(np.diff(turned) < 5): yield f"{side}{bone} does not turn more and more: {np.round(turned)} degrees"
            if abs(turned[0]) > 5 or turned[-1] < .6 * ROLL: yield f"{side}{bone} turns {turned[0]:.0f} degrees at its beginning and {turned[-1]:.0f} at its end, of {ROLL}"


def as_without(vrm):
    """A program that knows no such joints: the upper arm and the forearm go with their own bones, all in one piece but at the joints."""
    for n in vrm.g["nodes"]: n.get("extensions", {}).pop("VRMC_node_constraint", None)
    for side, way in (("left", 1), ("right", -1)):
        now = Moved(vrm, {side + "Hand": about_x(ROLL)})
        for x in (.3, .45, .5):
            if abs(now.ring(way * x, THICK)[1]) > .01: yield f"the {side} arm turns at {x} although nothing turns it there"
        now = Moved(vrm, {side + "LowerArm": about_x(ROLL)})
        if abs(now.ring(way * .52, THICK)[1] - ROLL) > .01: yield f"the {side} forearm does not turn with its bone"


def goes_along(vrm):
    """A sleeve turns as the skin does. A stiff ring keeps its form and turns nearly as the skin under it. What hangs stays below the skin where it hung."""
    now = Moved(vrm, {"leftHand": about_x(ROLL)})
    for x in (.45, .5, .55, .6):
        if abs(now.ring(x, THICK)[1] - now.ring(x, THICK + .006)[1]) > 2: yield f"the sleeve turns {now.ring(x, THICK + .006)[1]:.0f} degrees at {x}, the skin {now.ring(x, THICK)[1]:.0f}"
    now = Moved(vrm, {"rightLowerArm": about_x(ROLL)})
    whole, turned = now.ring(-RING, THICK + .005)
    skin = now.ring(-RING, THICK)[1]
    if abs(whole - 1) * THICK > STILL: yield f"the ring is bent, {whole:.3f} as thick"
    if abs(turned - skin) > BESIDE: yield f"the ring turns {turned:.0f} degrees, the skin under it {skin:.0f}"
    if abs(now.ring(-.356, THICK + .012)[1] - turned) > .01: yield f"the ring's buckle turns {now.ring(-.356, THICK + .012)[1]:.0f} degrees, the ring {turned:.0f}"
    names = [n.get("name") for n in vrm.g["nodes"]]
    stood, rest = pose.stand(vrm, {"leftHand": about_x(ROLL)}), pose.stand(vrm, {})
    i = names.index("Charm_0")
    a, b = (m[i][:3, 3] - (0, HIGH, 0) for m in (rest, stood))
    turned, skin = np.degrees(np.arctan2(a[1] * b[2] - a[2] * b[1], a[1] * b[1] + a[2] * b[2])), Moved(vrm, {"leftHand": about_x(ROLL)}).ring(CHARM, THICK)[1]
    if abs(turned - skin) > BESIDE: yield f"what hangs goes round by {turned:.0f} degrees, the skin where it hangs by {skin:.0f}"


def four_bones():
    """Where trunk, upper arm and forearm all move a point, the file has no room for all joints: then those that roll give way, and each bone keeps its share."""
    with tempfile.TemporaryDirectory() as home:
        file, _ = figure(home, crowded=True)
        vrm = look.Vrm(file)
        places = {k: (above, mathutils.Vector((x, -z, y))) for k, (above, (x, y, z)) in json.load(open(os.path.join(home, "parts.json")))["bones"].items()}
        places.update({"right" + k[4:]: (above.replace("left", "right"), mathutils.Vector((-v.x, v.y, v.z))) for k, (above, v) in list(places.items()) if k.startswith("left")})
        shares = weights.field({"armpit": CROWDED}, places, places["head"][1].z / 1.335)[0]("Body")      # the bones' own, which this does not test
        joints = {f"{s}{b}Twist{i}": s + b for s in ("left", "right") for b in ("UpperArm", "LowerArm") for i in (1, 2)}
        far = crowd = 0
        for i, p in vrm.parts:
            at, names = vrm.table(p["attributes"]["POSITION"]), [vrm.g["nodes"][j]["name"] for j in vrm.g["skins"][vrm.g["nodes"][i]["skin"]]["joints"]]
            for (x, y, z), J, W in zip(at.tolist(), vrm.table(p["attributes"]["JOINTS_0"]).astype(int), vrm.table(p["attributes"]["WEIGHTS_0"])):
                if abs(np.hypot(y - HIGH, z) - THICK) > 1e-4: continue
                now, there = {}, shares(mathutils.Vector((x, -z, y)))
                for j, w in zip(J, W): now[joints.get(names[j], names[j])] = now.get(joints.get(names[j], names[j]), 0) + w
                crowd += sum(w > .01 for w in there.values()) == 4
                far = max(far, max(abs(now.get(b, 0) - there.get(b, 0)) for b in {*now, *there}))
        if not crowd: yield "no point has four bones: this check sees nothing"
        if far > .002: yield f"a bone has {far:.3f} more or less of a point than without the joints"


def pointed(plain, more):
    """Bent far, the skin right behind the elbow stays as far from the joint as at rest, on a line half-way between both bones. A forearm that only rolls leaves no notch there. more: the figure with "elbow"; plain, without, has to be seen to lose its point."""
    for side, way in (("left", 1), ("right", -1)):
        joint = np.array([way * ELBOW, HIGH, 0])
        def behind(vrm, turn):
            m = Moved(vrm, {side + "LowerArm": turn})
            i = np.linalg.norm(m.rest - (joint - (0, 0, THICK)), axis=1).argmin()
            return (m.now[i] - joint) / THICK
        lost, kept = behind(look.Vrm(plain), about_y(-way * BENT)), behind(look.Vrm(more), about_y(-way * BENT))
        if np.linalg.norm(lost) > LOST: yield f"without the setting the {side} elbow keeps {np.linalg.norm(lost):.2f} of its point: this check sees nothing"
        if np.linalg.norm(kept) < POINT: yield f"the {side} elbow keeps only {np.linalg.norm(kept):.2f} of its point"
        off = np.degrees(np.arccos(np.clip(kept @ about_y(-way * BENT / 2) @ (0, 0, -1) / np.linalg.norm(kept), -1, 1)))
        if off > 5: yield f"the {side} elbow points {off:.0f} degrees beside the middle"
        now = Moved(look.Vrm(more), {side + "LowerArm": about_x(ROLL)})
        thin = min(now.ring(way * (ELBOW + d), THICK)[0] for d in (-.03, -.015, 0, .015, .03))
        if thin < FULL: yield f"the {side} elbow is only {thin:.2f} as thick as at rest when the forearm rolls"


def ordinary(file, many=8):
    """The new joints are no bones of a person, and the file is whole."""
    g = pose.Glb(file).g
    rolling = {i for i, n in enumerate(g["nodes"]) if "VRMC_node_constraint" in n.get("extensions", {})}
    if len(rolling) != many: yield f"{len(rolling)} joints turn with another, not {many}: two in each half of each arm, and with \"elbow\" one in each elbow"
    if wrong := [b for b, n in g["extensions"]["VRMC_vrm"]["humanoid"]["humanBones"].items() if n["node"] in rolling]: yield f"they are bones of the person: {wrong}"
    r = subprocess.run([sys.executable if "python" in os.path.basename(sys.executable) else "python3", "-I", os.path.join(HERE, "file.py"), file], capture_output=True, text=True)
    if r.returncode: yield (r.stdout + r.stderr)[-300:]


def thinned():
    """For the release the tool bends an arm in Blender, which knows no constraints. The joint in the elbow has to turn there by half of what the forearm does, as in a player."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    arm = bpy.data.objects.new("Armature", bpy.data.armatures.new("Armature"))
    bpy.context.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for side, way in (("left", 1), ("right", -1)):
        for name, x, above in (("UpperArm", SHOULDER, None), ("LowerArm", ELBOW, "UpperArm"), ("LowerArmBend", ELBOW, "UpperArm")):
            b = arm.data.edit_bones.new(side + name)
            b.head, b.tail = (way * x, 0, HIGH), (way * x, 0, HIGH + .03)
            if above: b.parent = arm.data.edit_bones[side + above]
    bpy.ops.object.mode_set(mode="OBJECT")
    trim.bend(arm, {side + "LowerArmBend": (side + "UpperArm", None, side + "LowerArm", .5, False) for side in ("left", "right")})
    for side in ("left", "right"):
        upper, lower, joint = (arm.pose.bones[side + b].matrix.to_quaternion() for b in ("UpperArm", "LowerArm", "LowerArmBend"))
        off = np.degrees(joint.rotation_difference(upper.slerp(lower, .5)).angle)
        if min(off, 360 - off) > .1: yield f"the joint in the {side} elbow is {min(off, 360 - off):.0f} degrees off"


def sloping():
    """Arms that hang down in the rest pose do not turn about x: they get no such joints, and the tool says so."""
    with tempfile.TemporaryDirectory() as home:
        file, said = figure(home, slope=.5)
        if any("VRMC_node_constraint" in n.get("extensions", {}) for n in pose.Glb(file).g["nodes"]): yield "they got them"
        if said.count("does not lie along x") != 4: yield "nothing is said about it for each half of each arm"


bad = 0
with tempfile.TemporaryDirectory() as home, tempfile.TemporaryDirectory() as other:
    file, _ = figure(home)
    more, _ = figure(other, elbow=[.04, .02])
    for question, faults in (("the arm turns gradually and stays full", gradually(look.Vrm(file))), ("a sleeve, a stiff ring and what hangs go along", goes_along(look.Vrm(file))), ("without the constraints all stands as if there were no such joints", as_without(look.Vrm(file))),
                             ("each bone keeps its share where four move a point", four_bones()), ("a bent elbow keeps its point", pointed(file, more)), ("they are no bones of a person", [*ordinary(file), *ordinary(more, 10)]), ("sloping arms get none", sloping()), ("bent for the release the elbow's joint goes half-way", thinned())):
        faults = list(faults)
        bad += bool(faults)
        print("FAULT" if faults else "OK", question + (": " + ", ".join(faults) if faults else ""))
sys.exit(bad > 0)
