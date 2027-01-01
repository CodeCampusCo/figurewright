"""Do a character's own joints, "joints" in parts.json, carry a garment that hangs on the arms, and does what "by" reads stand where it should? Puts a made-up figure together with tool/assemble.py and moves the file that comes out.

    blender -b --factory-startup --python-exit-code 1 --python check/joints.py

Where the garment has to be is worked out from the places of shoulder, elbow and mark, not from the joints. OK or FAULT for each question; with a fault it ends with 1."""
import contextlib, io, json, os, re, subprocess, sys, tempfile
import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "../tool")]
import look, moves, pose, trim, weights

SHOULDER, ELBOW, HIGH, AT, LIFT = .16, .4, 1.3, .28, .0625      # AT: where on the arm the garment hangs
STILL, TURNED = 2e-5, .1      # metres and degrees that rounding makes
BONES = {"hips": [None, [0, .9, 0]], "spine": ["hips", [0, 1, 0]], "chest": ["spine", [0, 1.15, 0]], "neck": ["chest", [0, 1.35, 0]], "head": ["neck", [0, 1.42, 0]],
         "leftUpperLeg": ["hips", [.08, .86, 0]], "leftLowerLeg": ["leftUpperLeg", [.08, .47, 0]], "leftFoot": ["leftLowerLeg", [.08, .08, 0]],
         "leftUpperArm": ["chest", [SHOULDER, HIGH, 0]], "leftLowerArm": ["leftUpperArm", [ELBOW, HIGH, 0]], "leftHand": ["leftLowerArm", [.62, HIGH, 0]]}
JOINTS = {"leftBelow": {"from": "chest", "at": [AT, -1.7, 0]}, "leftSling": {"from": "chest", "at": [SHOULDER, HIGH, 0], "aim": ["leftLowerArm", "x"]}, "leftUpright": {"from": "leftSling", "at": [AT, HIGH, 0], "aim": ["leftBelow", "-y"]},
          "leftHalf": {"from": "leftSling", "at": [AT, HIGH, 0], "roll": ["leftUpperArm", .5]}, "leftThigh": {"from": "hips", "at": [.08, .86, 0], "roll": ["leftUpperLeg", .5]}}


PERSON = lambda: {**(left := {k: (above, Vector((x, -z, y))) for k, (above, (x, y, z)) in BONES.items()}), **{"right" + k[4:]: (above.replace("left", "right"), Vector((-v.x, v.y, v.z))) for k, (above, v) in left.items() if k.startswith("left")}}


def box(name, x, y, z):
    """Each of x, y, z: from, to; z up."""
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.name = o.data.name = name
    for v in o.data.vertices: v.co = [a + (b - a) * (c + .5) for c, (a, b) in zip(v.co, (x, y, z))]
    o.data.materials.append(bpy.data.materials.get("skin") or bpy.data.materials.new("skin"))
    return [v.co[:] for v in o.data.vertices]


def figure(home, **more):
    """A panel hangs from each arm, and a cuff takes half of the left arm's roll."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    box("Body", (-.7, .7), (-.03, .03), (HIGH - .03, HIGH + .03))
    box("Head", (-.08, .08), (-.08, .08), (1.42, 1.6))
    by = {"Cuff": [[p, {"leftHalf": 1}] for p in box("Cuff", (AT - .01, AT + .01), (-.05, .05), (HIGH - .05, HIGH + .05))]}
    for side, way in (("left", 1), ("right", -1)): by["Panel_" + side] = [[p, {side + "Upright": 1}] for p in box("Panel_" + side, (way * AT - .002, way * AT + .002), (-.06, .06), (.9, HIGH))]
    json.dump(by, open(os.path.join(home, "weights.json"), "w"))
    bpy.ops.export_scene.gltf(filepath=os.path.join(home, "all.glb"), export_format="GLB")
    json.dump({"name": "Made up", "authors": ["figurewright"], "source": "all.glb", "keep": ".", "face": "^Head", "edge": [[".", 0]], "unlit": "^$", "outline": [[".", 0, [0, 0, 0]]], "layers": {}, "bones": BONES, "joints": JOINTS, "moves": [{"parts": "^(Cuff|Panel)", "by": "weights.json"}], **more}, open(os.path.join(home, "parts.json"), "w"))
    file = os.path.join(home, "made-up.vrm")
    r = subprocess.run([bpy.app.binary_path, "-b", "--factory-startup", "--python-exit-code", "1", "--python", os.path.join(HERE, "../tool/assemble.py"), "--", os.path.join(home, "parts.json"), file], capture_output=True, text=True)
    if r.returncode: sys.exit("FAULT the figure does not go together: " + (r.stdout + r.stderr)[-1500:])
    return file


def about(axis, degrees): return pose.matrix(np.array([*(np.eye(3)["xyz".index(axis)] * np.sin(np.radians(degrees / 2))), np.cos(np.radians(degrees / 2))]))


def angle(a, b): return np.degrees(np.arctan2(np.linalg.norm(np.cross(a, b)), a @ b))


def held(vrm, stood, joint):
    """The points that a joint holds wholly: at rest, and as the bones stand."""
    rest, now = [], []
    for i, p in vrm.parts:
        at, names = vrm.table(p["attributes"]["POSITION"]).astype(float), [vrm.g["nodes"][j]["name"] for j in vrm.g["skins"][vrm.g["nodes"][i]["skin"]]["joints"]]
        on = [names[j[w.argmax()]] == joint and w.max() > .999 for j, w in zip(vrm.table(p["attributes"]["JOINTS_0"]).astype(int), vrm.table(p["attributes"]["WEIGHTS_0"]))]
        h = vrm.held(i, p, stood)
        rest.append(at[on])
        now.append((np.einsum("pij,pj->pi", h[:, :3, :3], at) + h[:, :3, 3])[on])
    return np.vstack(rest), np.vstack(now)


POSES = {"lowered": lambda way: about("z", -way * 70), "lowered and rolled": lambda way: about("z", -way * 70) @ about("x", 80), "ahead and rolled": lambda way: about("y", -way * 80) @ about("x", -60), "raised": lambda way: about("z", way * 60)}


def hangs(vrm):
    """The top of the panel lies on the line from shoulder to elbow, as far out as at rest, and its lower end points at the mark under it, however the arm rolls."""
    node = {n.get("name"): i for i, n in enumerate(vrm.g["nodes"])}
    for how, turn in POSES.items():
        for side, way in (("left", 1), ("right", -1)):
            stood = pose.stand(vrm, {side + "UpperArm": turn(way)})
            shoulder, elbow = (stood[node[side + b]][:3, 3] for b in ("UpperArm", "LowerArm"))
            rest, now = held(vrm, stood, side + "Upright")
            if not len(rest): yield f"no point hangs from {side}Upright"; continue
            up = rest[:, 1] > rest[:, 1].mean()
            top, low = now[up].mean(0), now[~up].mean(0)
            if (off := np.linalg.norm(top - shoulder - (elbow - shoulder) * (AT - SHOULDER) / (ELBOW - SHOULDER))) > STILL: yield f"{how}, the {side} panel is {1000 * off:.1f} mm off the arm"
            mark = np.array([way * AT, -1.7, 0]) + stood[node["chest"]][:3, 3] - (0, 1.15, 0)
            if (off := angle(low - top, mark - top)) > TURNED: yield f"{how}, the {side} panel hangs {off:.1f} degrees askew"


def half(vrm):
    rest, now = held(vrm, pose.stand(vrm, {"leftUpperArm": about("x", 60)}), "leftHalf")
    a, b = (p - p.mean(0) for p in (rest, now))
    if np.abs(b - a @ about("x", 30).T).max() > STILL: yield "the cuff does not take 30 of the arm's 60 degrees"


def as_without(vrm):
    """A program that knows no constraints: what hangs stays as in the T-pose on the bone that carries its joints."""
    for n in vrm.g["nodes"]: n.get("extensions", {}).pop("VRMC_node_constraint", None)
    rest, now = held(vrm, pose.stand(vrm, {"leftUpperArm": about("z", -70)}), "leftUpright")
    if np.abs(now - rest).max() > STILL: yield "the panel moves although nothing moves it"


def lifted(bare, up):
    """With "lift" every joint stands that much higher, the marks too, and follows the same as before."""
    for a, b, p, q in zip(bare.g["nodes"], up.g["nodes"], pose.stand(bare, {}), pose.stand(up, {})):
        if a.get("extensions") != b.get("extensions"): yield f"{a['name']} follows something else"
        if a["name"] in [*BONES, *JOINTS] and np.abs(q - p - LIFT * np.outer(np.eye(4)[1], np.eye(4)[3])).max() > STILL: yield f"{a['name']} is not higher by the lift"


def thinned():
    """For the release the tool bends the figure in Blender, which knows no constraints: there too the joints have to point where they should."""
    bones = PERSON()
    helpers = moves.own_joints({"joints": JOINTS}, bones, list(bones))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    arm = bpy.data.objects.new("Armature", bpy.data.armatures.new("Armature"))
    bpy.context.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for name, (above, at, *_) in {**bones, **helpers}.items():
        b = arm.data.edit_bones.new(name)
        b.head, b.tail = at, Vector(at) + Vector((0, 0, .03))
        if above: b.parent = arm.data.edit_bones[above]
    bpy.ops.object.mode_set(mode="OBJECT")
    def off():
        bone = arm.pose.bones
        turn = lambda b: np.array((bone[b].matrix @ arm.data.bones[b].matrix_local.inverted()).to_3x3())
        head = lambda b: np.array(bone[b].head)
        for side, way in (("left", 1), ("right", -1)):
            yield side + "Sling", angle(turn(side + "Sling") @ (way, 0, 0), head(side + "LowerArm") - head(side + "UpperArm"))
            yield side + "Upright", angle(turn(side + "Upright") @ (0, 0, -1), head(side + "Below") - head(side + "Upright"))
        yield "leftThigh", angle(turn("leftThigh") @ (0, 0, 1), about("x", 40) @ (0, 0, 1))      # the leg is drawn up by 80
    for left_out in ("Sling$|Thigh$", "Upright$", None):      # without the slings all else stands right, since chest and mark bend alike
        for p in arm.pose.bones: p.matrix_basis.identity()
        bpy.context.view_layer.update()
        trim.bend(arm, {}, {k: v for k, v in helpers.items() if not (left_out and re.search(left_out, k))})
        for name, far in off():
            if left_out and re.search(left_out, name) and far < 5: yield f"{name} stands right by itself: this check sees nothing"
            if not left_out and far > TURNED: yield f"{name} is {far:.1f} degrees off"


def refused():
    """What the build says to joints and weights that it cannot use."""
    bones = PERSON()
    person, at = list(bones), [.2, 1, 0]
    try:
        moves.own_joints({"joints": JOINTS}, {**bones, "leftLowerArm": ("leftSling", bones["leftLowerArm"][1])}, person)
        yield "it takes a forearm that hangs from the joint that aims at it"
    except SystemExit as e:
        if "leftLowerArm hangs from leftSling" not in str(e): yield f"to a forearm on a joint it says: {e}"
    bones["leftLowerArmTwist"] = "leftLowerArm", Vector((.5, 0, 1.3))
    A, sling = {"from": "chest", "at": at}, JOINTS["leftSling"]
    for what, said, given in (("a name that is taken", "already", {"leftHand": A}), ("a mirror's name that is taken", "already", {"leftA": A, "rightA": A}), ("a name of the file's own", "a name is", {"Clothes": A}), ("a name with a number, as chains make them", "a name is", {"skirt_1": A}),
                              ("an unknown bone to hang from", "is called", {"a": {**A, "from": "tail"}}), ("an unknown bone to follow", "cannot follow", {"a": {**A, "aim": ["tail", "x"]}}), ("one that hangs from a later one", "is called", {"a": {**A, "from": "b"}, "b": A}), ("one that hangs from itself", "is called", {"a": {**A, "from": "a"}}),
                              ("one that follows itself", "cannot follow", {"a": {**A, "aim": ["a", "x"]}}), ("one that follows what hangs from it", "cannot follow", {"a": {**A, "aim": ["b", "-y"]}, "b": {"from": "a", "at": [.2, .5, 0]}}), ("two that follow each other", "cannot follow", {"a": {**A, "roll": ["b"]}, "b": {**A, "roll": ["a"]}}),
                              ("one that follows a joint that follows", "itself follows", {"leftSling": sling, "b": {**A, "roll": ["leftSling"]}}), ("one that hangs from a joint of the tool's own", "is called", {"a": {**A, "from": "leftLowerArmTwist"}}), ("one that follows a joint of the tool's own", "cannot follow", {"a": {**A, "roll": ["leftLowerArmTwist"]}}),
                              ("an axis that is none", "the axis one of", {"leftA": {**sling, "aim": ["leftLowerArm", "w"]}}), ("the opposite axis", "not the one that points", {"leftA": {**sling, "aim": ["leftLowerArm", "-x"]}}), ("a mark at the joint's own place", "not the one that points", {"a": A, "b": {**A, "aim": ["a", "x"]}}),
                              ("a share above 1", "the share", {"leftA": {**sling, "aim": ["leftLowerArm", "x", 1.5]}}), ("a share that is no number", "the share", {"a": {**A, "roll": ["chest", True]}}), ("both kinds at once", "it needs", {"leftA": {**sling, "roll": ["chest"]}}), ("a key that is none", "it needs", {"a": {**A, "to": at}}), ("no place", "it needs", {"a": {"from": "chest"}})):
        try: moves.own_joints({"joints": given}, bones, person)
        except SystemExit as e:
            if said not in str(e): yield f"to {what} it says: {e}"
            continue
        yield f"it takes {what}"
    with tempfile.TemporaryDirectory() as home:
        file, P = os.path.join(home, "w.json"), [Vector((0, 0, 1))]
        for what, said, rows in (("weights of another build", "no place", [[[0, 0, 1.001], {"chest": 1}]]), ("a joint that is not there", "not there", [[[0, 0, 1], {"tail": 1}]]), ("shares that do not make 1", "make 1", [[[0, 0, 1], {"chest": .5}]]), ("a piece without weights", "says nothing", [])):
            json.dump({"A": rows}, open(file, "w"))
            try: weights.told(file, "A", P, bones)
            except SystemExit as e:
                if said not in str(e): yield f"to {what} it says: {e}"
                continue
            yield f"it takes {what}"


def told():
    """An aim that is off in the T-pose turns the cloth there: the build says by how much. The mark is 1 m down and .1 beside, and half of the turn is taken."""
    said = io.StringIO()
    with contextlib.redirect_stdout(said): moves.own_joints({"joints": {"mark": {"from": "chest", "at": [.1, .3, 0]}, "a": {"from": "chest", "at": [0, 1.3, 0], "aim": ["mark", "-y", .5]}}}, PERSON(), list(PERSON()))
    if "a 2.9" not in said.getvalue(): yield f"it says: {said.getvalue()}"


def shared():
    """What "by" gives to an arm's bone is passed on to its roll joints beside what it gives to those."""
    bones = PERSON()
    bones.update({k: v[:2] for k, v in weights.rolls(bones).items()})
    a, b = bones["leftLowerArm"][1], bones["leftHand"][1]
    for t in (.1, .4, .7, 1):
        p = a.lerp(b, t)
        whole, mixed = weights.spread({"leftLowerArm": 1}, p, bones), weights.spread({"leftLowerArm": .5, "leftLowerArmTwist1": .5}, p, bones)
        want = {k: .5 * whole.get(k, 0) + .5 * (k == "leftLowerArmTwist1") for k in {*whole, "leftLowerArmTwist1"}}
        if max(abs(mixed.get(k, 0) - w) for k, w in want.items()) > 1e-6: yield f"at {t} of the forearm {mixed}, not {want}"


def whole(file):
    r = subprocess.run([sys.executable if "python" in os.path.basename(sys.executable) else "python3", "-I", os.path.join(HERE, "file.py"), file], capture_output=True, text=True)
    if r.returncode: yield (r.stdout + r.stderr)[-300:]


bad = 0
with tempfile.TemporaryDirectory() as home, tempfile.TemporaryDirectory() as other:
    file, up = figure(home), figure(other, lift=LIFT)
    for question, faults in (("what hangs on an arm goes with it and stays upright", hangs(look.Vrm(file))), ("half of a roll is taken", half(look.Vrm(file))), ("lifted all does the same, only higher", [*lifted(look.Vrm(file), look.Vrm(up)), *hangs(look.Vrm(up))]), ("without the constraints all stands as in the T-pose", as_without(look.Vrm(file))),
                             ("bent for the release the joints follow too", thinned()), ("what cannot work is refused", refused()), ("an aim that is off at rest is told", told()), ("no weight from \"by\" is lost beside the roll joints", shared()), ("the file is whole", [*whole(file), *whole(up)])):
        faults = list(faults)
        bad += bool(faults)
        print("FAULT" if faults else "OK", question + (": " + ", ".join(faults) if faults else ""))
sys.exit(bad > 0)
