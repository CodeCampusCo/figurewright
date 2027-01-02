"""Does a breast with "bust_press" in parts.json give way to an arm, no deeper than asked, and come out across from it? Puts a made-up figure together with tool/assemble.py and lets its arms press, with the preview's own player in node.

    blender -b --factory-startup --python-exit-code 1 --python check/press.py

OK or FAULT for each question; with a fault it ends with 1. Faults are planted in finished files: a question that does not find its own is a fault too. Needs node. Whether it looks right only pictures tell."""
import json, os, struct, subprocess, sys, tempfile
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "../tool"), HERE]      # the tool first: both have a chains.py
import look, pose, press, stances

ROWS, ACROSS = 72, 64      # rings from the middle to the wrist, points round each
BUST, AT, DEEP = [1.29, 1.13], (.095, 1.21), .015      # its two heights, where it is foremost, and how deep an arm presses it in
STILL = 1e-4      # metres that rounding makes in a file and in the constraints
OVER = .004      # metres, chosen: how much further than asked a place may go in, since it is carried along by more than one joint
THIN = (.08, 1.2), .045      # another breast, for uneven figures: where it is foremost, and how far it stands out
OUT = .002      # metres, chosen: how far the side across from a push comes out at least, and the near one goes in
turned = lambda *t: pose.matrix(stances.turned(t))


def body(size, flat=False, thin=()):
    """One tube from hand to hand, as high as a chest in the middle, with two round breasts in front. thin: on which sides the other breast is, 1 for the left, -1 for the right."""
    t, a = np.linspace(-2, 2, 2 * ROWS + 1), np.arange(ACROSS) * 2 * np.pi / ACROSS
    points = []
    for v in t:
        u = abs(v)
        x, k = np.sign(v) * (.17 * u if u < 1 else .17 + .455 * (u - 1)), 1 - (lambda s: s * s * (3 - 2 * s))(np.clip((u - .6) / .4, 0, 1))
        for b in a:
            y, z = (.04 + .04 * k) * np.sin(b), 1.3 + (.04 + .03 * k + (.2 * k if np.cos(b) < 0 else 0)) * np.cos(b)
            at, out = THIN if np.sign(x) in thin else (AT, .06)
            swell = 0 if flat else out * max(0, 1 - ((abs(x) - at[0]) / .07) ** 2 - ((z - at[1]) / .075) ** 2) ** .75 if y < 0 else 0
            points.append((x, y - swell, z))
    faces = [[(i + 1) * ACROSS + j, (i + 1) * ACROSS + (j + 1) % ACROSS, i * ACROSS + (j + 1) % ACROSS, i * ACROSS + j] for i in range(2 * ROWS) for j in range(ACROSS)]
    return np.array(points) * size, faces


def made(home, size=1, flat=False, thin=(), outfit=None, **more):
    """Puts one together; gives the file, or what was said against it."""
    os.makedirs(home, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    head = [(x, y, z) for z in (1.5, 1.6) for x, y in ((-.08, -.08), (.08, -.08), (.08, .08), (-.08, .08))]
    charm = [(x, y, z) for z in np.linspace(1.5, 1.38, 7) for x, y in ((-.005, .145), (.005, .145), (.005, .155), (-.005, .155))]      # hangs behind the head, where a test asks for it
    for name, points, faces in (*([("Charm", np.array(charm), [(i * 4 + j, i * 4 + 4 + j, i * 4 + 4 + (j + 1) % 4, i * 4 + (j + 1) % 4) for i in range(6) for j in range(4)])] if "moves" in more else []), ("Body", *body(size, flat, thin)), ("Head", np.array(head) * size, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(p) for p in points], [], faces)
        mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
        mesh.materials.append(bpy.data.materials.new(name))
        bpy.context.collection.objects.link(bpy.data.objects.new(name, mesh))
    bpy.ops.export_scene.gltf(filepath=os.path.join(home, "all.glb"), export_format="GLB")
    bones = {"hips": [None, [0, .9, 0]], "spine": ["hips", [0, .98, 0]], "chest": ["spine", [0, 1.08, 0]], "neck": ["chest", [0, 1.385, 0]], "head": ["neck", [0, 1.46, 0]], "leftUpperLeg": ["hips", [.08, .86, 0]], "leftLowerLeg": ["leftUpperLeg", [.08, .47, 0]], "leftFoot": ["leftLowerLeg", [.08, .08, 0]],
             "leftShoulder": ["chest", [.02, 1.32, 0]], "leftUpperArm": ["leftShoulder", [.17, 1.3, 0]], "leftLowerArm": ["leftUpperArm", [.4, 1.3, 0]], "leftHand": ["leftLowerArm", [.625, 1.3, 0]]}
    json.dump({"name": "Made up", "authors": ["figurewright"], "source": "all.glb", "keep": ".", "face": "^Head", "edge": [[".", 0]], "unlit": "^$", "outline": [[".", 0, [0, 0, 0]]], "layers": {}, "shoulder": "fan", "bust": [size * h for h in BUST], "bones": {k: [above, [size * v for v in at]] for k, (above, at) in bones.items()}, **more}, open(os.path.join(home, "parts.json"), "w"))
    if outfit: json.dump(outfit, open(os.path.join(home, "outfit.json"), "w"))
    file = os.path.join(home, "made-up.vrm")
    r = subprocess.run([bpy.app.binary_path, "-b", "--factory-startup", "--python-exit-code", "1", "--python", os.path.join(HERE, "../tool/assemble.py"), "--", os.path.join(home, "parts.json"), file, *([os.path.join(home, "outfit.json")] if outfit else [])], capture_output=True, text=True)
    return file if not r.returncode else (r.stdout + r.stderr).strip()


def sound(said):
    if not os.path.exists(said): sys.exit("FAULT the figure does not go together: " + said[-1500:])
    return said


class Skin(look.Vrm):
    """A finished file; where its breasts' skin stands."""
    def __init__(self, file, size=1):
        super().__init__(file)
        self.file, self.size = file, size
        self.node = {n["name"]: i for i, n in enumerate(self.g["nodes"]) if "name" in n}
        self.i, self.p = next((i, p) for i, p in self.parts if self.g["materials"][p["material"]]["name"] == "Body")
        self.at = self.table(self.p["attributes"]["POSITION"])
        self.normal = self.table(self.p["attributes"]["NORMAL"])

    def moved(self, nodes):
        h = self.held(self.i, self.p, nodes)
        return np.einsum("pij,pj->pi", h[:, :3, :3], self.at) + h[:, :3, 3], np.einsum("pij,pj->pi", h[:, :3, :3], self.normal)

    def pressed(self, stances, after=None):
        """For each of them where all nodes stand, once nothing on springs moves any more. after: a stance held before."""
        told = lambda t: {b: np.asarray(m).ravel().tolist() for b, m in t.items()}
        places = pose.swung(self.file, [{"turns": told(t), **({"after": told(after)} if after else {})} for t in stances])
        if places is None: sys.exit("FAULT nothing was pressed: node is needed")
        return places


def stance(down, ahead, bent, roll, way=1):
    """An arm's stance, in degrees. way: 1 for the left one, -1 for the right."""
    side = "left" if way > 0 else "right"
    return {side + "UpperArm": turned(("x", -roll), ("z", -way * down), ("y", -way * ahead)), side + "LowerArm": turned(("y", -way * bent))}



MANY = np.random.default_rng(1).uniform((0, 0, 20, -90), (90, 110, 140, 90), (250, 4))      # down, ahead, bent and rolled by chance
PUSHES = {"inner": ((1, 0), (46, 105, 37, 81), (54, 101, 103, 0), (57, 108, 108, 59)), "upper": ((0, -1), (36, 39, 137, -59), (35, 55, 132, -48))}      # the side that has to come out: where the arm comes from, seen from the front, and its poses


def presses(f, off, deep, way=1):
    """However an arm lies, no place of the breast gives way much further than asked; pushed plainly from one side, the near side goes in and the one across comes out."""
    x, y, z = (f.at / f.size * [way, 1, 1]).T
    d = np.stack([x - AT[0], y - AT[1]], 1)
    far = np.hypot(*d.T)
    front = (x > 0) & (z > .05) & (far < .06)
    def goes(stances):
        for t, here in zip(stances, f.pressed(stances)):
            (a, _), (b, normal) = f.moved(here), off.moved(pose.stand(off, t))
            yield ((a - b) * normal).sum(1) / f.size
    most = max(-g[front].min() for g in goes([stance(*p, way) for p in MANY]))
    f.said = [f"gives way by up to {1000 * most:.0f} mm"]
    if most > deep + OVER: yield f"a place gives way by {1000 * most:.0f} mm"
    if most < deep / 2: yield f"no place gives way by more than {1000 * most:.0f} mm"
    for side, (from_, *angles) in PUSHES.items():
        near, across = (front & (far > .025) & (d @ np.array(s) > .8 * far) for s in (from_, [-v for v in from_]))
        for g in goes([stance(*a, way) for a in angles]):
            f.said.append(f"{side} {1000 * g[across].mean():+.1f} mm against {1000 * g[near].mean():+.1f}")
            if g[across].mean() < OUT: yield f"{side} side comes out by {1000 * g[across].mean():.1f} mm only"
            if g[near].mean() > -OUT: yield f"the side across from the {side} one does not give way"


def rest(f, off):
    """In the T-pose the skin stands where it does without the setting, and after a press it comes back there."""
    for t in ({}, {"leftUpperArm": turned(("z", -80), ("y", 20))}):
        if (far := np.linalg.norm(f.moved(f.pressed([t], stance(*PUSHES["inner"][1]))[0])[0] - off.moved(pose.stand(off, t))[0], axis=1).max()) > 10 * STILL: yield f"it stands {1000 * far:.1f} mm otherwise"


def sides(f, left, right):
    """f has the left breast of one even figure and the right one of another: what was made for each stands where that figure has it."""
    for side, other in (("left", left), ("right", right)):
        here, there = f.worlds(), other.worlds()
        far, name = max((np.linalg.norm((here[i] - there[other.node[n]])[:3, 3]), n) for n, i in f.node.items() if n.startswith(side + "Bust"))
        if far > 10 * STILL: yield f"{name} stands {1000 * far:.1f} mm from where it is on a figure with two such breasts"


def still(f):
    """With nothing to push them the breasts stay as they are, however the shoulders and the trunk move: f is a file without what pushes."""
    places = pose.swung(f.file, [{"motion": id, "t": t, "caught": True} for id in ("twist", "dance") for t in np.arange(.2, 2, .1)])
    local = lambda nodes, side, k: np.linalg.inv(nodes[f.node[side + "Bust"]]) @ nodes[f.node[side + "Bust" + k]]
    at_rest = f.worlds()
    far = max(np.linalg.norm((local(now, side, k) - local(at_rest, side, k))[:3, 3]) for now in places for side in ("left", "right") for k in ("WholeEnd", "SideEnd"))
    if far > 10 * STILL: yield f"a ball is {1000 * far:.1f} mm from its place with nothing near"


def proportion(f, large):
    """A figure 1.3 times as large, pressed 1.3 times as deep, stands as the small one does."""
    some = [stance(*p) for p in MANY[::10]]
    for t, a, b in zip(some, f.pressed(some), large.pressed(some)):
        if (off := np.linalg.norm(large.moved(b)[0] / large.size - f.moved(a)[0], axis=1).max()) > .002: yield f"it stands {1000 * off:.1f} mm otherwise"; return


def refused(home):
    """Values that cannot be, a setting without its bust, and a chest from which nothing stands out."""
    for i, (what, more) in enumerate((("too deep", {"bust_press": .03}), ("no depth", {"bust_press": 0}), ("a word", {"bust_press": "soft"}), ("true", {"bust_press": True}), ("a name of its colliders that is taken", {"bust_press": DEEP, "colliders": {press.NAME: [{"bone": "chest", "at": [0, 1.2, 0], "radius": .01}]}, "moves": [{"parts": "^Charm$", "hang": {"name": "Charm", "from": "head", "joints": 3, "pushed_by": [press.NAME], "hit": [.002, .005], "pull": 1, "gravity": 1, "drag": .5}}]}), ("a flat chest", {"bust_press": DEEP, "flat": True}))):
        if "PRESS" not in (said := made(os.path.join(home, str(i)), **more)): yield f"{what} passes" if os.path.exists(said) else f"{what} is not told: {said[-200:]}"
    try: press.wanted({"shoulder": "fan", "bust_press": DEEP})
    except SystemExit: pass
    else: yield "without \"bust\" it passes"


bad = 0
def answer(question, faults, f=None):
    global bad
    faults = list(faults)
    bad += bool(faults)
    print("FAULT" if faults else "OK", question + (f" ({'; '.join(f.said)})" if f else "") + (": " + ", ".join(faults) if faults else ""))
def constraint(f, name): return next(iter(f.g["nodes"][f.node[name]]["extensions"]["VRMC_node_constraint"]["constraint"].values()))
def springs(f): return f.g["extensions"]["VRMC_springBone"]["springs"]
def lonely(f): [s.pop("colliderGroups") for s in springs(f)]
def limp(f): [j.update(stiffness=0) for s in springs(f) for j in s["joints"]]
def loose(f): [s.update(center=f.node["chest"]) for s in springs(f)]
def spoilt(f, home, change):
    """The same file with something changed in it."""
    change(f)
    data = open(f.file, "rb").read()
    n = struct.unpack("<I", data[12:16])[0]
    head = json.dumps(f.g).encode()
    head += b" " * (-len(head) % 4)
    file = os.path.join(home, "spoilt.vrm")
    open(file, "wb").write(struct.pack("<III", 0x46546C67, 2, len(head) + len(data) - n) + struct.pack("<II", len(head), 0x4E4F534A) + head + data[20 + n:])
    return Skin(file)


with tempfile.TemporaryDirectory() as home:
    files = {k: sound(made(os.path.join(home, k), **more)) for k, more in {"off": {}, "on": {"bust_press": DEEP}, "large": {"size": 1.3, "bust_press": 1.3 * DEEP}, "null": {"bust_press": None}, "bare": {"bust": None}, "outfit": {"bust_press": DEEP, "outfit": {"bust": None}}, "uneven": {"thin": (-1,), "bust_press": DEEP}, "thin": {"thin": (1, -1), "bust_press": DEEP}}.items()}
    same = lambda a, b: [] if open(files[a], "rb").read() == open(files[b], "rb").read() else ["the files differ"]
    f, off, large = Skin(files["on"]), Skin(files["off"]), Skin(files["large"], 1.3)
    answer("an arm presses the breast in, and it comes out across from it", presses(f, off, DEEP), f)
    answer("so does the right one under the right arm", presses(f, off, DEEP, -1), f)
    answer("on an uneven body each side is measured by itself", sides(Skin(files["uneven"]), f, Skin(files["thin"])))
    answer("with no arm near it stays still in motion", still(spoilt(Skin(files["on"]), home, lonely)))
    answer("without a press it stands as it does without the setting", rest(f, off))
    answer("a larger figure gives the same picture", proportion(f, large))
    answer("null is as if it were not there", same("off", "null"))
    answer("an outfit that switches the bust off switches it off too", same("bare", "outfit"))
    answer("what cannot be is refused", refused(os.path.join(home, "refused")))
    for what, question, change in (("a breast that stays pressed in", lambda g: rest(g, off), limp), ("one that swings with the shoulder", still, lambda g: (lonely(g), loose(g)))):
        answer(f"planted, {what}: found", [] if [*question(spoilt(Skin(files["on"]), home, change))] else ["it was not found"])
    def across(f):
        for side in ("left", "right"): constraint(f, side + "BustInner")["source"], constraint(f, side + "BustOuter")["source"] = constraint(f, side + "BustOuter")["source"], constraint(f, side + "BustInner")["source"]
    def deep(f):
        for side in ("left", "right"): constraint(f, side + "BustYield")["weight"] *= 2.5
    for what, change, word in (("a breast that comes out towards the arm", across, "comes out"), ("one that gives way too far", deep, "gives way")):
        answer(f"planted, {what}: found", [] if any(word in w for w in presses(spoilt(Skin(files["on"]), home, change), off, DEEP)) else ["it was not found"])
sys.exit(bad > 0)
