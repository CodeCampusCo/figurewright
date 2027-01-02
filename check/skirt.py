"""Do the chains of a skirt stay beside each other when one thigh is raised? Puts a made-up figure in a short skirt together with tool/assemble.py and moves the file that comes out, also with a tail and a bead that hang from the skirt itself; springs, colliders and the release of what hangs there are left out. A long sash, hung from the belt over the skirt, is moved with its springs by check/swing.mjs, which needs node. How "pull" and "gravity" arrive at the joints is asked of one bare chain, and of the tail in the file; whether a bent chain runs as one curve, of a bare one along a curve.

    blender -b --factory-startup --python-exit-code 1 --python check/skirt.py

With "shares" neighbours have to keep together and the first joints have to stay at the belt. With "thighs" both have to be seen to fail: there a chain goes wholly with a thigh or with the hips, and the cloth between two such chains is torn.
OK or FAULT for each question; with a fault it ends with 1."""
import json, math, os, subprocess, sys, tempfile
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "../tool"), HERE]      # check/ has a chains.py too
import chains, look, moves, pose, trim, weights

BELT, HEM, CHAINS, JOINTS = 1.0, .74, 28, 4
SHARES = [[-180, 0], [-60, 0], [0, .45], [30, 1], [60, .95], [100, .2], [130, 0], [180, 0]]
APART = .22      # metres, chosen: how far two neighbours may come apart, tips included. At rest .06; the widest here .17 with "shares" and .41 with "thighs", with the thigh level .15 and .34
CARRIES = 2      # the chain that a tail and a bead hang from, 32 degrees to the left
FOLLOWS = 80      # degrees, chosen: how far the chain before a thigh has to turn with it when that is raised by 90; here it turns by 89
TAIL = {"pull": [2, 1, .5], "gravity": [.5, 1, 3]}
ROUND = 2.5      # chosen: how many times the even turn a "soft" chain may turn at its sharpest; here 1.5, and 2.2 where "closer" makes the bones shorter. Without "soft" it also turns back at each joint, more than 5 times as far as that
ENOUGH = .7      # chosen: how much of its joints' turn the line of a "soft" chain takes at least; here about all of it, a stiff one none
LAIN = .004      # metres, chosen: how far what hangs from the cloth may shift against it
LEFT = .001      # metres, chosen: how far a first joint may leave its place
LIFT = .06
SASH = {"name": "Sash", "from": "hips", "joints": 8, "pull": .4, "gravity": .5, "drag": .6, "hit": [.005, .05]}
MOVES = ("walk", .2), ("dance", .5), ("run", .15)      # moments, seconds, in which the skirt goes through the sash where nothing pushes that. Around each footfall of the run, .6 to .1, it does so with the colliders too
OFF, UNDER = .02, .05      # metres, chosen: how far the colliders may move the sash at rest, and how far under the floor it has to get in sitting without them; here .012 and .19
BONES = {"hips": [None, [0, .9, 0]], "spine": ["hips", [0, 1, 0]], "chest": ["spine", [0, 1.15, 0]], "neck": ["chest", [0, 1.35, 0]], "head": ["neck", [0, 1.42, 0]],
         "leftUpperLeg": ["hips", [.08, .9, 0]], "leftLowerLeg": ["leftUpperLeg", [.08, .47, 0]], "leftFoot": ["leftLowerLeg", [.08, .08, 0]],
         "leftUpperArm": ["chest", [.16, 1.3, 0]], "leftLowerArm": ["leftUpperArm", [.4, 1.3, 0]], "leftHand": ["leftLowerArm", [.62, 1.3, 0]]}


def about(axis, degrees):
    a = math.radians(degrees) / 2
    return pose.matrix(np.array([*(np.eye(3)["xyz".index(axis)] * math.sin(a)), math.cos(a)]))


RAISED = {"straight ahead, level": about("x", -90), "ahead, past level": about("x", -115), "ahead and out to the side": about("y", 35) @ about("x", -110), "out to the side": about("z", 45), "behind": about("x", 30)}


def tube(name, rows, across=96):
    """rows: height, half width, half depth."""
    a, n = np.linspace(0, 2 * math.pi, across, endpoint=False), len(rows)
    m = bpy.data.meshes.new(name)
    m.from_pydata([(w * math.sin(k), -d * math.cos(k), z) for z, w, d in rows for k in a], [], [(i * across + j, i * across + (j + 1) % across, (i + 1) * across + (j + 1) % across, (i + 1) * across + j) for i in range(n - 1) for j in range(across)])
    m.materials.append(bpy.data.materials.new("skin" if name in ("Body", "Head") else name))
    o = bpy.data.objects.new(name, m)
    bpy.context.collection.objects.link(o)
    return o


def skirt(): return tube("Skirt", [(z, .15 + .1 * (BELT + .04 - z) / (BELT + .04 - HEM), .11 + .07 * (BELT + .04 - z) / (BELT + .04 - HEM)) for z in np.linspace(BELT + .04, HEM, 40)])
def hang(**how): return {"name": "skirt", "from": "hips", "chains": CHAINS, "joints": JOINTS, "start": BELT, "pull": .5, "gravity": .2, "drag": .6, "pushed_by": [], **how}


def figure(home, carrier=None, **how):
    """carrier: what a tail hangs from that begins on the cloth, with a bead beside it."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tube("Body", [(z, .15, .1) for z in np.linspace(.1, 1.3, 60)])
    tube("Head", [(z, .08, .08) for z in np.linspace(1.42, 1.6, 8)])
    skirt()
    if carrier:
        for name, rows in (("Tail", np.linspace(.84, .5, 30)), ("Bead", (.8, .79))):
            for v in tube(name, [(z, .006, .006) for z in rows], 8).data.vertices:
                down, a = (BELT + .04 - max(v.co.z, HEM)) / (BELT + .04 - HEM), math.radians((CARRIES + .5) * 360 / CHAINS)
                v.co.x, v.co.y = v.co.x + (.16 + .1 * down) * math.sin(a), v.co.y - (.12 + .07 * down) * math.cos(a)
    bpy.ops.export_scene.gltf(filepath=os.path.join(home, "all.glb"), export_format="GLB")
    json.dump({"name": "Made up", "authors": ["figurewright"], "source": "all.glb", "keep": ".", "face": "^Head", "edge": [[".", 0]], "unlit": "^$", "outline": [[".", 0, [0, 0, 0]]], "layers": {}, "bones": BONES, "moves": [{"parts": "^Skirt$", "with": "trunk", "hang": hang(**how)}, *([{"parts": "^Tail$", "like": "^Skirt$", "hang": {k: v for k, v in {**hang(), "name": "Tail", "from": carrier, "start": .76, "chains": None, **TAIL}.items() if v is not None}}, {"parts": "^Bead$", "with": carrier}] if carrier else [])]}, open(os.path.join(home, "parts.json"), "w"))
    file = os.path.join(home, "made-up.vrm")
    r = subprocess.run([bpy.app.binary_path, "-b", "--factory-startup", "--python-exit-code", "1", "--python", os.path.join(HERE, "../tool/assemble.py"), "--", os.path.join(home, "parts.json"), file], capture_output=True, text=True)
    if r.returncode and carrier: return (r.stdout + r.stderr)[-1500:]
    if r.returncode: sys.exit("FAULT the figure does not go together: " + (r.stdout + r.stderr)[-1500:])
    return look.Vrm(file)


def sash(home, *pushed_by):
    """A figure on soles with a sash of .85 over its skirt, 32 degrees to the left, where the thigh carries the skirt."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tube("Body", [(z, .15, .1) for z in np.linspace(.1, 1.3, 60)]), tube("Head", [(z, .08, .08) for z in np.linspace(1.42, 1.6, 8)]), skirt()
    for v in tube("Sash", [(z, .006, .006) for z in np.linspace(BELT, .15, 60)], 8).data.vertices:
        down, a = (BELT + .04 - max(v.co.z, HEM)) / (BELT + .04 - HEM), math.radians((CARRIES + .5) * 360 / CHAINS)
        v.co.x, v.co.y = v.co.x + (.17 + .1 * down) * math.sin(a), v.co.y - (.13 + .07 * down) * math.cos(a)
    bpy.ops.export_scene.gltf(filepath=os.path.join(home, "all.glb"), export_format="GLB")
    json.dump({"name": "Made up", "authors": ["figurewright"], "source": "all.glb", "keep": ".", "face": "^Head", "edge": [[".", 0]], "unlit": "^$", "outline": [[".", 0, [0, 0, 0]]], "layers": {}, "bones": BONES, "lift": LIFT, "colliders": {"under": {"fit": "chains", "of": "skirt", "radius": .05}, "floor": {"fit": "floor"}},
               "moves": [{"parts": "^Skirt$", "with": "trunk", "hang": hang(shares=SHARES)}, {"parts": "^Sash$", "with": "hips", "hang": {**SASH, "pushed_by": [*pushed_by]}}]}, open(os.path.join(home, "parts.json"), "w"))
    file = os.path.join(home, "made-up.vrm")
    r = subprocess.run([bpy.app.binary_path, "-b", "--factory-startup", "--python-exit-code", "1", "--python", os.path.join(HERE, "../tool/assemble.py"), "--", os.path.join(home, "parts.json"), file], capture_output=True, text=True)
    if r.returncode: sys.exit("FAULT the figure with a sash does not go together: " + (r.stdout + r.stderr)[-1500:])
    vrm = look.Vrm(file)
    r = subprocess.run(["node", os.path.join(HERE, "swing.mjs"), file], input=json.dumps([{"turns": {}}, {"motion": "sit", "t": 2.5}, {"motion": "sit", "t": 2.5, "scale": 2}, *({"motion": m, "t": t, "caught": True} for m, t in MOVES)]), capture_output=True, text=True)
    if r.returncode: sys.exit("FAULT the sash cannot be swung: " + r.stderr[-1500:])
    return vrm, [np.array(m).reshape(-1, 4, 4).transpose(0, 2, 1) for m in json.loads(r.stdout)]


def lies(made):
    """Where the joints of the sash are at rest, how deep it lies under the floor in sitting (metres), also where a player makes the figure twice as large, and how often it goes through the skirt in each of the MOVES. The skirt here is the faces between the lines of its chains."""
    vrm, (rest, sits, large, *moments) = made
    names = {n.get("name"): i for i, n in enumerate(vrm.g["nodes"])}
    own = [names[f"Sash_{i}"] for i in range(SASH["joints"])]
    times = [0] * len(moments)
    for n, now in enumerate(moments):
        cloth, line = np.array([[now[names[f"skirt{i}_{k}"]][:3, 3] for k in range(JOINTS)] for i in range(CHAINS)]), now[own][:, :3, 3]
        beside = np.roll(cloth, -1, 0)
        for p, q, r in (x for i in range(CHAINS) for k in range(JOINTS - 1) for x in ((cloth[i, k], beside[i, k], cloth[i, k + 1]), (beside[i, k], beside[i, k + 1], cloth[i, k + 1]))):
            for u, v in zip(line, line[1:]):
                m = np.array([q - p, r - p, u - v]).T
                if abs(np.linalg.det(m)) < 1e-12: continue
                x, y, t = np.linalg.solve(m, u - p)
                times[n] += bool(x >= 0 and y >= 0 and x + y <= 1 and 0 <= t <= 1)
    return rest[own][:, :3, 3], [-now[own][1:, 1, 3].min() for now in (sits, large)], times


def pushed(both, under, floor):
    """under, floor: with that collider alone."""
    (rest, deep, times), (_, deep_, times_), (rest_, held, times__) = lies(both), lies(under), lies(floor)
    if (off := np.linalg.norm(rest - rest_, axis=1).max()) > OFF: yield f"at rest the skirt pushes it {1000 * off:.0f} mm off its place"
    for how, d, d_, d__ in zip(("", ", twice as large,"), deep, deep_, held):
        if max(d, d__) > 0: yield f"in sitting{how} it lies {1000 * max(d, d__):.0f} mm under the floor"
        if d_ < UNDER: yield f"without the floor{how} it lies only {1000 * d_:.0f} mm under it: this check sees nothing"
    for (motion, _), n, n_, n__ in zip(MOVES, times, times_, times__):
        if n or n_: yield f"in {motion} the skirt goes through it"
        if not n__: yield f"in {motion} the skirt does not go through it without the collider either: this check sees nothing"


def level():
    """The floor has no part in where a curtain's chains hang, even at its height."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    low, at = skirt(), []
    for v in low.data.vertices: v.co.z -= HEM
    for by in ([], ["floor"]):
        bones = {"hips": (None, chains.Vector((0, 0, BELT - HEM)))}
        hung = chains.Chains({"colliders": {"floor": {"fit": "floor"}}}, "", [low], bones)
        hung.hang(hang(start=BELT - HEM, end=.001, pushed_by=by, hit=[.005, .05]), [low])
        at.append([tuple(p) for _, p in bones.values()])
    if at[0] != at[1]: yield f"it moves a joint by {max(np.linalg.norm(np.subtract(a, b)) for a, b in zip(*at)):.3f} m"


def joints(vrm, turns):
    """The places of the joints: chain, joint, x y z."""
    names, stood = {n.get("name"): i for i, n in enumerate(vrm.g["nodes"])}, pose.stand(vrm, turns)
    return np.array([[stood[names[f"skirt{i}_{k}"]][:3, 3] for k in range(JOINTS)] for i in range(CHAINS)])


def raised(vrm):
    """For each pose of either thigh and of both: the widest place between two neighbours, and how far a first joint has left the belt."""
    rest = joints(vrm, {})
    for how, turn in RAISED.items():
        left, right = {"leftUpperLeg": turn}, {"rightUpperLeg": np.diag([-1, 1, 1]) @ turn @ np.diag([-1, 1, 1])}
        for side, m in (("left thigh", left), ("right thigh", right), ("both thighs", {**left, **right})):
            now = joints(vrm, m)
            yield f"{side} {how}", np.linalg.norm(now - np.roll(now, 1, 0), axis=2).max(), np.linalg.norm(now[:, 0] - rest[:, 0], axis=1).max()


def together(vrm):
    for how, wide, left in raised(vrm):
        if wide > APART: yield f"{how}: two neighbours are {wide:.2f} m apart"
        if left > LEFT: yield f"{how}: a first joint has gone {left:.3f} m from the belt"


def follow(vrm):
    rest = joints(vrm, {})
    way = lambda p: (p[:, -1] - p[:, 0]) / np.linalg.norm(p[:, -1] - p[:, 0], axis=1)[:, None]
    for side, own in (("left", rest[:, 0, 0] > 0), ("right", rest[:, 0, 0] < 0)):
        most = np.degrees(np.arccos(np.clip((way(rest) * way(joints(vrm, {side + "UpperLeg": about("x", -90)}))).sum(1), -1, 1)))[own].max()
        if most < FOLLOWS: yield f"{side}: raised by 90 degrees, the thigh turns no chain on its side by more than {most:.0f}"


def carried(vrm):
    """With the thigh raised the bead and the tail's first joint stand to their joint of the skirt as at rest, and the tail's upper end stays where it lay on the cloth."""
    if isinstance(vrm, str): yield "the figure does not go together: " + vrm; return
    names, turn = {n.get("name"): i for i, n in enumerate(vrm.g["nodes"])}, {"leftUpperLeg": about("x", -90)}
    at = {}
    for when, stood in (("rest", pose.stand(vrm, {})), ("now", pose.stand(vrm, turn))):
        back = np.linalg.inv(stood[names[f"skirt{CARRIES}_1"]])
        seen = lambda p: p @ back[:3, :3].T + back[:3, 3]
        points = {}
        for i, p in vrm.parts:
            v, h = vrm.table(p["attributes"]["POSITION"]).astype(float), vrm.held(i, p, stood)
            points[vrm.g["materials"][p["material"]]["name"]] = np.einsum("pij,pj->pi", h[:, :3, :3], v) + h[:, :3, 3]
        tail = points["Tail"]
        if when == "rest":
            top = tail[:, 1] > .8
            under = [np.linalg.norm(points["Skirt"] - q, axis=1).argmin() for q in tail[top]]
        at[when] = seen(points["Bead"]), seen(stood[names["Tail_0"]][:3, 3][None]), np.linalg.norm(tail[top] - points["Skirt"][under], axis=1), stood[names["Tail_0"]][:3, 3]
    if np.linalg.norm(at["now"][3] - at["rest"][3]) < .1: yield "the tail does not move: this check sees nothing"
    for what, k in (("the bead", 0), ("the tail's first joint", 1), ("the tail's upper end on the cloth", 2)):
        if (off := np.abs(at["now"][k] - at["rest"][k]).max()) > LAIN: yield f"{what} is {1000 * off:.0f} mm off"


def seen_to_fail(vrm):
    """The thigh straight ahead is enough."""
    how, wide, left = next(raised(vrm))
    if wide <= APART: yield f"{how}: neighbours are only {wide:.2f} m apart, so this check sees nothing"
    if left <= LEFT: yield f"{how}: no first joint leaves the belt, so this check sees nothing"


def thinned(vrm):
    """For the release the tool bends the figure in Blender, which knows no constraints: the chains have to stand there as in a player."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bones = {"hips": (None, chains.place(BONES["hips"][1])), "leftUpperLeg": ("hips", chains.place(BONES["leftUpperLeg"][1])), "rightUpperLeg": ("hips", chains.place([-.08, .9, 0]))}
    cloth = skirt()
    hung = chains.Chains({}, "", [cloth], bones)
    hung.hang(hang(shares=SHARES), [cloth])
    names, stood = {n.get("name"): i for i, n in enumerate(vrm.g["nodes"])}, pose.stand(vrm, {})
    bones = {k: (above, chains.place(stood[names[k]][:3, 3])) for k, (above, _) in bones.items()}      # the file's places, up to 2 mm from these
    arm = bpy.data.objects.new("Armature", bpy.data.armatures.new("Armature"))
    bpy.context.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for name, (above, at) in bones.items():
        b = arm.data.edit_bones.new(name)
        b.head, b.tail = at, at + chains.Vector((0, 0, .03))
        if above: b.parent = arm.data.edit_bones[above]
    bpy.ops.object.mode_set(mode="OBJECT")
    trim.bend(arm, hung.turning)
    turn = np.array((arm.pose.bones["leftUpperLeg"].matrix @ arm.data.bones["leftUpperLeg"].matrix_local.inverted()).to_3x3())
    swap = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]])      # Blender has z up, the file y
    there = joints(vrm, {"leftUpperLeg": swap @ turn @ swap.T})
    off = max(np.linalg.norm(swap @ np.array(arm.pose.bones[f"skirt{i}_{k}"].head) - there[i, k]) for i in range(CHAINS) for k in range(JOINTS))
    if np.linalg.norm(there - joints(vrm, {}), axis=2).max() < .1: yield "no chain moves: this check sees nothing"
    if off > .001: yield f"a joint is {1000 * off:.0f} mm off"


def refused():
    """What the build says to a table it cannot use."""
    for what, how in (("degrees that do not rise", {"shares": [[0, 0], [0, 1]]}), ("a share above 1", {"shares": [[-180, 0], [180, 1.5]]}), ("one row", {"shares": [[0, 1]]}), ("a share that breaks off", {"shares": [[-60, 0], [60, .5]]}), ("ends that differ behind", {"shares": [[-180, 0], [180, .5]]}), ("another bone than the hips", {"shares": SHARES, "from": "spine"}), ("thighs with another bone than the hips", {"thighs": 100, "from": "spine"}), ("both ways at once", {"shares": SHARES, "thighs": 100}),  ("a centre that swings itself, which VRM forbids", {"centre": "skirt2_1"}), *((f"{k}: {v}", {k: v}) for k in ("pull", "gravity") for v in ([], [.1] * JOINTS, [.1, -1], [[.1]]))):
        said = []
        moves.hang(hang(**how), said.append, {}, {"hips": 0, "spine": 0})
        if not said: yield f"it takes {what}"
    for what, shares, taken in (("a table that gives no chain a share", [[21, 0], [22, 1], [23, 0]], ()), ("a name that is taken", SHARES, ("skirt2_left",))):
        bones, cloth = {"hips": (None, chains.Vector((0, 0, .9))), **{b: ("hips", chains.Vector()) for b in taken}}, skirt()
        try: chains.Chains({}, "", [cloth], bones).hang(hang(shares=shares), [cloth])
        except SystemExit: continue
        yield f"it takes {what}"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bones = {k: (above, chains.place(at)) for k, (above, at) in BONES.items()}
    bones.update({"right" + k[4:]: (above.replace("left", "right"), chains.Vector((-at.x, at.y, at.z))) for k, (above, at) in list(bones.items()) if k.startswith("left")})
    body, rod = tube("Body", [(z, .15, .1) for z in np.linspace(.1, 1.3, 60)]), tube("Rod", [(z, .006, .006) for z in np.linspace(.84, .5, 30)], 8)
    for v in rod.data.vertices: v.co.x += .14
    for good, hit in ((True, .01), (False, .07)):      # the rod stands .06 beside the thigh's middle
        hung = chains.Chains({"colliders": {"legs": {"fit": "legs"}}}, "", [body, rod], dict(bones))
        hung.hang({"name": "Rod", "from": "hips", "joints": 4, "pull": .5, "gravity": .2, "drag": .6, "pushed_by": ["legs"], "hit": [hit, .08]}, [rod])
        try:
            least = min(r for *_, r in hung.springs()[1]["legs"])
            if not good or least <= 0: yield f"with a joint beside it that is {hit} thick it makes a thigh of {least:.3f}"
        except SystemExit as e:
            if good or "collider legs" not in str(e) or "Rod_" not in str(e): yield f"with a joint beside the thigh that is {hit} thick it says: {e}"
    over = {"under": {"fit": "chains", "of": "skirt", "radius": .05}}
    for what, c in (("a radius of 0", {"radius": 0}), ("no radius", {"radius": None}), ("no chain", {"which": []}), ("a chain by half", {"which": [1.5]}), ("a chain twice", {"which": [1, 1]}), ("a pattern for a name", {"of": "skirt.*"}), ("a floor with a radius", {"fit": "floor"})):
        if not moves.colliders({"colliders": {"under": {k: v for k, v in {**over["under"], **c}.items() if v is not None}}}, BONES): yield f"as a collider it takes {what}"
    for c in (over["under"], {**over["under"], "which": [0, 3]}, {"fit": "floor"}):
        if said := moves.colliders({"colliders": {"under": c}}, BONES): yield f"it refuses a good collider: {said}"
    rod_, cloth = {**SASH, "name": "Rod", "joints": 4, "pushed_by": ["under"]}, skirt()
    for what, which, entries, good in (("the skirt first", None, "SR", True), ("what it pushes first", None, "RS", False), ("a chain that there is not", [0, CHAINS], "SR", False), ("a skirt that pushes itself", None, "s", False), ("a chain that is no curtain", None, "1R", False)):
        hung = chains.Chains({"colliders": {"under": {**over["under"], **({"which": which} if which else {})}}}, "", [cloth, rod], dict(bones))
        try:
            for e in entries: hung.hang({"S": hang(shares=SHARES), "s": hang(shares=SHARES, pushed_by=["under"], hit=[.005, .05]), "R": rod_, "1": {**rod_, "name": "skirt1", "pushed_by": []}}[e], [rod if e in "R1" else cloth])
            hung.springs()
            if not good: yield f"it takes {what}"
        except SystemExit as e:
            if good: yield f"it refuses {what}: {e}"
    with tempfile.TemporaryDirectory() as home:
        said = figure(home, carrier=f"skirt{CHAINS}_1", shares=SHARES)
        if not isinstance(said, str) or "no entry hangs a chain with a joint" not in said: yield "it takes a joint that no chain has"
    try: chains.old_hair({"guides": {"pull": [.5, .2], "drag": .6, "hit": [.003, .011], "file": "none"}}, [], hung)
    except SystemExit: pass
    except OSError: yield "it takes a list in the older guides"
    for what, how in (("table", {"shares": SHARES}), ("joint to hang from", {"from": "Tail-L_2"})):
        said = []
        moves.hang(hang(**how), said.append, {}, {"hips": 0})
        if said: yield f"it refuses a good {what}: {said}"


def each_joint(vrm):
    """"pull" and "gravity" as they arrive at the joints: of a bare chain with bones of unequal length, and in the file at those of the tail, by name. The last joint is the tip, set as the one before."""
    def right(what, got, long, pull, gravity):
        want = [(60 * p * l, 60 * p * l * g) for p, l, g in zip(pull, long, gravity)]
        if len(got) != len(want) + 1 or np.abs(np.array(got) - [*want, want[-1]]).max() > .002: yield f"{what} gives {got}, not {np.round(want, 3).tolist()}"
    long = [.1, .2, .05, .15, .3]
    for what, how, pull, gravity in (("one number each", {"pull": .5, "gravity": .2}, [.5] * 5, [.2] * 5), ("a list each", {"pull": [.5, .25, .1], "gravity": [1, 2]}, [.5, .25, .1, .1, .1], [1, 2, 2, 2, 2]), ("a list of one and a number", {"pull": [.5], "gravity": .2}, [.5] * 5, [.2] * 5), ("a value for every joint", {"pull": .5, "gravity": [1, 2, 3, 4, 5]}, [.5] * 5, [1, 2, 3, 4, 5])):
        K, said, bones = {"name": "Rod", "from": "hips", "joints": 6, "drag": .6, "pushed_by": [], **how}, [], {"hips": (None, chains.Vector((0, 0, .9)))}
        moves.hang(K, said.append, {}, bones)
        if said: yield f"it refuses {what}: {said}"
        hung = chains.Chains({}, "", [], bones)
        hung.add("Rod", [chains.Vector((0, 0, .9 - sum(long[:i]))) for i in range(6)], "hips", K)
        yield from right(what, [(j["stiffness"], j["gravityPower"]) for _, j in hung.springs()[0][0][3]], long, pull, gravity)
    if isinstance(vrm, str): return      # carried() says so
    nodes, set_ = {n.get("name"): n for n in vrm.g["nodes"]}, {vrm.g["nodes"][j["node"]].get("name"): (j["stiffness"], j["gravityPower"]) for s in vrm.g["extensions"]["VRMC_springBone"]["springs"] for j in s["joints"]}
    yield from right("the tail in the file", [set_[f"Tail_{i}"] for i in range(JOINTS)], [np.linalg.norm(nodes[f"Tail_{i + 1}"]["translation"]) for i in range(JOINTS - 1)], TAIL["pull"], TAIL["gravity"])


def bent(closer=0, line=((0, 0, 1.6), (0, 0, 1.4), (0, 0, .75)), **how):
    """A chain of 5 joints, .65 long, along a straight curve, each but the tip turned by as much as the one above it, 90 degrees in all: how far the line of the piece turns within each 2 cm, over how far it would if it turned evenly. The curve begins more than a bone above the first joint. Measured from half a bone above that to half a bone before the tip: beyond, even a "soft" chain leans back by a fifth of one joint's turn, since no other joint evens it out."""
    K, bones = {"along": "line.json", "from": "head", "joints": 5, "start": 1.4001, "closer": closer, "pull": .5, "gravity": .2, "drag": .6, "pushed_by": [], **how}, {"head": (None, chains.Vector((0, 0, 1.5)))}
    said, lock = [], bpy.data.objects.new("Lock", bpy.data.meshes.new("Lock")); moves.hang(K, said.append, {}, bones)
    if said: raise SystemExit(said)
    with tempfile.TemporaryDirectory() as home:
        json.dump({"Lock": line}, open(os.path.join(home, "line.json"), "w")); hung = chains.Chains({}, home, [lock], bones); hung.hang(K, [lock])
    at = [bones[f"Lock_{i}"][1].z for i in range(5)]; carried, here = {None: (np.eye(2), np.array([0, at[0]]), np.array([0, at[0]]))}, np.array([0, at[0]])
    for i in range(4):
        a = math.radians(90 / 4 * (i + 1)); turn = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]); carried[f"Lock_{i}"] = (turn, np.array([0, at[i]]), here); here = here + turn @ [0, at[i + 1] - at[i]]
    places = [sum(w * (carried[b][0] @ ([0, z] - carried[b][1]) + carried[b][2]) for b, w in hung.weights[lock.name](chains.Vector((0, 0, z))).items()) for z in np.arange(1.5 * at[0] - .5 * at[1], (at[3] + at[4]) / 2, -.0025)]
    way = np.degrees(np.unwrap(np.arctan2(*np.diff(places, axis=0).T))); return (way[:-8] - way[8:]) / (90 / .65 * .02)


def one_curve():
    wrong = False
    for what, key, how, want in (("a curtain", True, {"chains": CHAINS}, "does not go with"), ("one chain", True, {}, "does not go with"), ("a word", "yes", {"along": "line.json"}, "cannot be"), ("a curve", True, {"along": "line.json"}, None), ("a curve, off", False, {"along": "line.json"}, None)):
        said = []; K = {**hang(soft=key), **how}; [K.pop(k) for k in ("chains", "name") if k not in how]; K.update({} if "along" in how else {"name": "Lock"}); moves.hang(K, said.append, {}, {"hips": 0})
        if [want in s for s in said] != [True] if want else said: wrong = True; yield f"\"soft\": {key} with {what}: it says {said}"
    if wrong: return      # the rest hangs such chains
    try: bent(line=[(0, 0, 1.6), (0, 0, 1.4)], soft=True)
    except (SystemExit, Exception) as e:
        if "no length below its start" not in str(e): yield f"a curve that ends at its start: it says {e}"
    else: yield "it takes a curve that ends at its start"
    for closer in (0, .5):
        soft, plain = bent(closer, soft=True), bent(closer)
        if soft.min() < -.01 or soft.max() > ROUND: yield f"with \"soft\" and \"closer\" {closer} it turns by {soft.min():.1f} to {soft.max():.1f} times the even turn"
        if soft.mean() < ENOUGH: yield f"with \"soft\" and \"closer\" {closer} it turns by {soft.mean():.2f} of what its joints do"
        if plain.min() > -2: yield f"without \"soft\" nothing turns back: this check sees nothing ({plain.min():.1f} to {plain.max():.1f})"


def heaviest():
    """What is bent for the release has the weights that the file keeps."""
    m = bpy.data.meshes.new("point")
    m.from_pydata([(0, 0, 0)], [], [])
    o = bpy.data.objects.new("point", m)
    for b, w in (("a", .1), ("b", .3), ("c", .2), ("d", .25), ("e", .15)): o.vertex_groups.new(name=b).add([0], w, "REPLACE")
    weights.four(o, {})
    if (left := sorted(o.vertex_groups[g.group].name for g in m.vertices[0].groups)) != [*"bcde"]: yield f"of a, the lightest, to e there stay {left}"


bad = 0
with tempfile.TemporaryDirectory() as home, tempfile.TemporaryDirectory() as other, tempfile.TemporaryDirectory() as third, tempfile.TemporaryDirectory() as fourth, tempfile.TemporaryDirectory() as fifth, tempfile.TemporaryDirectory() as sixth:
    vrm, torn = figure(home, shares=SHARES), figure(other, thighs=101.5)
    tail = figure(third, carrier=f"skirt{CARRIES}_1", shares=SHARES)
    both, under, floor = sash(fourth, "under", "floor"), sash(fifth, "under"), sash(sixth, "floor")
    for question, faults in (("with \"shares\" neighbouring chains keep together", together(vrm)), ("the chains before a raised thigh go with it", follow(vrm)), ("with \"thighs\" they are seen to part", seen_to_fail(torn)), ("what hangs from a joint of the skirt goes with the cloth", carried(tail)), ("bent for the release the chains stand as in a player", thinned(vrm)), ("where five bones move a point, the lightest goes", heaviest()), ("each joint gets its own pull and gravity", each_joint(tail)), ("a \"soft\" chain bends as one curve, and without it is seen not to", one_curve()), ("the skirt and the floor push a sash that hangs over them, and without them it is seen to go through", pushed(both, under, floor)), ("the floor moves no chain of a curtain", level()), ("a table that cannot be used is refused", refused())):
        faults = list(faults)
        bad += bool(faults)
        print("FAULT" if faults else "OK", question + (": " + ", ".join(faults) if faults else ""))
sys.exit(bad > 0)
