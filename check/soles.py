"""Does a figure that "lift" in parts.json puts up onto its soles stay the same figure, and does a piece that moves "with": "place" go with the bones of its own place? Puts a made-up figure together with tool/assemble.py, with the lift and without.

    blender -b --factory-startup --python-exit-code 1 --python check/soles.py

OK or FAULT for each question; with a fault it ends with 1."""
import json, os, subprocess, sys, tempfile
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "../tool"), HERE]      # check/ has a chains.py too
import chains, moves, pose, weights

LIFT = .0625
STILL = 2e-6      # what rounding makes, in metres and in shares
NORMAL = 5e-4      # the same for the way a surface faces, which Blender keeps in 16 bits
THIN = .002      # metres, chosen: "off" below, and how far a thinned mesh may reach beside the other
ALIKE, APART = .001, .01      # shares of a bone, chosen: so near are a point's weights to those of its place, and so far off at least with "skin"; here .872
LOOKS = "lookLeft", "lookRight", "lookUp", "lookDown"
BONES = {"hips": [None, [0, .9, 0]], "spine": ["hips", [0, 1, 0]], "chest": ["spine", [0, 1.15, 0]], "neck": ["chest", [0, 1.35, 0]], "head": ["neck", [0, 1.42, 0]],
         "leftUpperLeg": ["hips", [.08, .9, 0]], "leftLowerLeg": ["leftUpperLeg", [.08, .47, 0]], "leftFoot": ["leftLowerLeg", [.08, .08, 0]],
         "leftUpperArm": ["chest", [.16, 1.3, 0]], "leftLowerArm": ["leftUpperArm", [.4, 1.3, 0]], "leftHand": ["leftLowerArm", [.62, 1.3, 0]]}
SKIRT = {"name": "skirt", "from": "hips", "chains": 12, "joints": 3, "start": 1, "shares": [[-180, 0], [-60, 0], [0, .5], [60, .9], [130, 0], [180, 0]], "pull": .5, "gravity": .2, "drag": .6, "pushed_by": ["thigh", "belly", "floor"], "hit": [.006, .01]}
MADE = {"name": "Made up", "authors": ["figurewright"], "source": "all.glb", "keep": ".", "face": "^Head", "edge": [[".", 0]], "unlit": "^$", "outline": [[".", 0, [0, 0, 0]]], "layers": {}, "bones": BONES, "elbow": [.04, .02],
        "colliders": {"thigh": {"bone": "leftUpperLeg", "at": [.08, .86, 0], "to": [.08, .5, 0], "radius": .06}, "belly": {"bone": "hips", "at": [0, .95, 0], "radius": .1}, "floor": {"fit": "floor"}},
        "release": {"margin": .005}}


def tube(name, heights, wide, deep, x=0, y=0, across=48):
    """Upright. Where the heights go down again it is the inner side."""
    a, n = np.linspace(0, 2 * np.pi, across, endpoint=False), len(heights)
    m = bpy.data.meshes.new(name)
    m.from_pydata([(x + w * np.sin(k), y - d * np.cos(k), z) for z, w, d in zip(heights, np.broadcast_to(wide, n), np.broadcast_to(deep, n)) for k in a], [], [(i * across + j, i * across + (j + 1) % across, (i + 1) * across + (j + 1) % across, (i + 1) * across + j) for i in range(n - 1) for j in range(across)])
    for name_ in ("skin", "eye_white"): m.materials.append(bpy.data.materials.get(name_) or bpy.data.materials.new(name_))
    m.shade_smooth()      # flat faces come back from the file apart, and nothing could be thinned
    o = bpy.data.objects.new(name, m)
    bpy.context.collection.objects.link(o)
    return o


def parts(home):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tube("Body", np.linspace(.1, 1.3, 40), .15, .1)
    head = tube("Head", np.linspace(1.42, 1.6, 12), .08, .08)
    for f in head.data.polygons[240:246]: f.material_index = 1
    head.shape_key_add(name="Basis")
    for i, name in enumerate(LOOKS):
        for k in head.shape_key_add(name=name).data[240:260]: k.co.x += .001 * (i + 1)
    tube("Hair", np.linspace(1.3, 1.62, 8), .09, .09)
    up, thick = np.linspace(.95, 1.28, 20), np.repeat([.008, .005], 20)
    tube("Shirt", np.r_[up, up[::-1]], .15 + thick, .1 + thick)
    tube("Skirt", np.linspace(1.04, .74, 20), .2, .15)
    tube("Stick", np.linspace(1.1, 1.5, 4), .01, .01, x=.68)
    tube("Sole", np.linspace(-LIFT, .05, 4), .05, .12, x=.08, y=-.05)      # Blender has the front at -y
    bpy.ops.export_scene.gltf(filepath=os.path.join(home, "all.glb"), export_format="GLB")


def figure(home, name, sole="place", **more):
    grip = {"name": "Stick", "at": [.68, 1.3, 0], "up": [0, 1, 0], "front": [0, 0, 1]}
    table = [("Hair", {"with": "head"}), ("Shirt", {"with": "skin"}), ("Skirt", {"with": "trunk", "hang": SKIRT}), ("Stick", {"with": "leftHand", "grip": grip}), ("Sole", {"with": sole})]
    spec, file = os.path.join(home, name + ".json"), os.path.join(home, name + ".vrm")
    json.dump({**MADE, "moves": [{"parts": f"^{n}$", **e} for n, e in table], **more}, open(spec, "w"))
    r = subprocess.run([bpy.app.binary_path, "-b", "--factory-startup", "--python-exit-code", "1", "--python", os.path.join(HERE, "../tool/assemble.py"), "--", spec, file], capture_output=True, text=True)
    if r.returncode: sys.exit("FAULT the figure does not go together: " + (r.stdout + r.stderr)[-1500:])
    return pose.Glb(file)


def differ(a, b, at=""):
    """Where two parts of a file's text say something else."""
    if isinstance(a, dict) and isinstance(b, dict) and a.keys() == b.keys(): return [x for k in a for x in differ(a[k], b[k], f"{at}/{k}")]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b): return [x for i, (p, q) in enumerate(zip(a, b)) for x in differ(p, q, f"{at}/{i}")]
    return [] if a == b or type(a) is type(b) is float and abs(a - b) < STILL else [at]


def lifted_alone(bare, up, thinned=False):
    """Points, and the joints with what holds the skin to them, are higher by the lift. All else a file says hangs on a joint and stays: colliders, gaze, constraints, grips, springs, shapes, weights, faces. thinned: rounding decides between faces that could go equally well, so that only how far each mesh and each of its shapes reaches is compared."""
    hips = next(n for n in bare.g["nodes"] if n.get("name") == "hips")
    hips["translation"][1] += LIFT
    hips["extras"] = {"lift": LIFT}
    words = [{k: v for k, v in vrm.g.items() if k not in ("accessors", "bufferViews", "buffers")} for vrm in (bare, up)]      # how long the tables are depends on how many points Blender splits for their normals: they are compared below, corner by corner
    if wrong := differ(*words): yield f"{len(wrong)} entries differ: {', '.join(wrong[:4])}"
    for a, b in zip(bare.g["skins"], up.g["skins"]):
        a, b = (vrm.table(s["inverseBindMatrices"]).astype(float) for vrm, s in ((bare, a), (up, b)))
        a[:, 13] -= LIFT
        if (off := np.abs(a - b).max()) > STILL: yield f"what holds the skin to the joints is off by {off:.4f}"
    for m, n in zip(bare.g["meshes"], up.g["meshes"]):
        for p, q in zip(m["primitives"], n["primitives"]):
            if thinned:
                for i, (d, e) in enumerate(zip([p["attributes"], *p.get("targets", [])], [q["attributes"], *q.get("targets", [])])):
                    a, b = (np.array([f(vrm.table(t["POSITION"]), 0) for f in (np.min, np.max)]) for vrm, t in ((bare, d), (up, e)))
                    if (off := np.abs(a + [0, LIFT * (i == 0 and m["name"] != "Stick"), 0] - b).max()) > (THIN if i == 0 else STILL): yield f"{m['name']} {i} reaches {off:.4f} further or less far"
                continue
            a, b = ([(f"{k} {i}", vrm.table(t)[vrm.table(r["indices"]).astype(int).ravel()].astype(float)) for i, d in enumerate([r["attributes"], *r.get("targets", [])]) for k, t in d.items()] for vrm, r in ((bare, p), (up, q)))
            if [(k, v.shape) for k, v in a] != [(k, v.shape) for k, v in b]: yield f"{m['name']} has other faces or tables"; continue
            for (k, v), (_, w) in zip(a, b):
                if k == "POSITION 0" and m["name"] != "Stick": v[:, 1] += LIFT      # a thing in the hand has the grip for its middle
                if (off := np.abs(v - w).max()) > (NORMAL if k.startswith("NORMAL") else STILL): yield f"{m['name']}: {k} is off by {off:.4f}"


def floor(*files):
    """The plane, and the top of the ball for players that know none."""
    for vrm in files:
        c = next(c for c in vrm.g["extensions"]["VRMC_springBone"]["colliders"] if "extensions" in c)
        plane, ball = c["extensions"]["VRMC_springBone_extended_collider"]["shape"]["plane"], c["shape"]["sphere"]
        if [*plane["offset"], *plane["normal"]] != [0, 0, 0, 0, 1, 0]: yield f"the plane is {plane}"
        if abs(ball["offset"][1] + ball["radius"]) > STILL: yield f"the ball's top is at {ball['offset'][1] + ball['radius']}"
        if vrm.g["nodes"][c["node"]].get("translation", [0, 0, 0]) != [0, 0, 0] or "hips" not in [vrm.g["nodes"][i].get("name") for i in vrm.g["nodes"][c["node"]]["children"]]: yield f"it hangs on node {c['node']}"


def everything(vrm):
    """What has to be in the file for the question above to mean something."""
    x = vrm.g["extensions"]
    found = {"shapes": any("targets" in p for m in vrm.g["meshes"] for p in m["primitives"]), "gaze": "lookAt" in x["VRMC_vrm"], "colliders": len(x["VRMC_springBone"].get("colliders", [])) > 1, "a grip": any(n.get("name") == "leftHandGrip" for n in vrm.g["nodes"]),
             **{how: any(how in n.get("extensions", {}).get("VRMC_node_constraint", {}).get("constraint", {}) for n in vrm.g["nodes"]) for how in ("roll", "rotation")}, **{n: any(m["name"] == n for m in vrm.g["meshes"]) for n in ("Face", "Hair", "Clothes")}}
    return [f"the made-up figure has no {k}" for k, there in found.items() if not there]


def smaller(whole, release, share=1):
    faces = lambda vrm: sum(vrm.g["accessors"][p["indices"]]["count"] for m in vrm.g["meshes"] for p in m["primitives"]) // 3
    if faces(release) >= share * faces(whole): yield f"{faces(release)} of {faces(whole)} faces are left: this check sees nothing"


def things(home):
    for end in (".glb", ".json"):
        a, b = (open(os.path.join(home, f"{name}-Stick{end}"), "rb").read() for name in ("bare", "up"))
        if a != b: yield f"the file of the thing in the hand differs ({end})"


def off_place(vrm):
    """The most by which a point of the sole has other shares than its own place gives; below the body's edge only the sole has points."""
    bones = {k: (above, chains.place(v)) for k, (above, v) in BONES.items()}
    bones.update({"right" + k[4:]: (above.replace("left", "right"), chains.Vector((-v.x, v.y, v.z))) for k, (above, v) in list(bones.items()) if k.startswith("left")})
    own, most, seen = weights.field(MADE, bones, bones["head"][1].z / 1.335)[0]("Body"), 0, 0
    for node in vrm.g["nodes"]:
        if "skin" not in node: continue
        names = [vrm.g["nodes"][j]["name"] for j in vrm.g["skins"][node["skin"]]["joints"]]
        for p in vrm.g["meshes"][node["mesh"]]["primitives"]:
            at, joints, shares = (vrm.table(p["attributes"][k]) for k in ("POSITION", "JOINTS_0", "WEIGHTS_0"))
            for i in np.flatnonzero(at[:, 1] < .09):
                has = {}
                for j, w in zip(joints[i].astype(int), shares[i]): has[names[j]] = has.get(names[j], 0) + w
                due = own(chains.place([float(c) for c in at[i]]))
                most, seen = max(most, *(abs(has.get(b, 0) - due.get(b, 0)) for b in has.keys() | due.keys())), seen + 1
    if not seen: sys.exit("FAULT the made-up figure has no sole")
    return most


def own_place(vrm):
    if (most := off_place(vrm)) > ALIKE: yield f"a point has {most:.3f} more or less of a bone than its place gives"


def seen_to_fail(vrm):
    if (most := off_place(vrm)) < APART: yield f"the nearest skin gives the sole the same, within {most:.3f}: this check sees nothing"


def refused():
    for lift in (-.01, 1.5, "0.06", True, None, [.06]):
        try: moves.sort({"lift": lift}, [], [], [])
        except SystemExit: continue
        yield f"it takes {lift!r}"
    for S in ({}, {"lift": 0}, {"lift": .06}):
        try: moves.sort(S, [], [], [])
        except SystemExit as e: yield f"it refuses {S}: {e}"


bad = 0
with tempfile.TemporaryDirectory() as home:
    parts(home)
    bare, up, skin = figure(home, "bare"), figure(home, "up", lift=LIFT), figure(home, "skin", sole="skin")
    release = [pose.Glb(os.path.join(home, name + "-release.vrm")) for name in ("bare", "up")]
    thin = {"margin": .005, "off": THIN}
    figure(home, "thin-bare", release=thin), figure(home, "thin-up", lift=LIFT, release=thin)
    thinned = [pose.Glb(os.path.join(home, f"thin-{name}-release.vrm")) for name in ("bare", "up")]
    for question, faults in (("the made-up figure has all that has a place", everything(bare)), ("with \"place\" a sole goes with the bones of its own place", own_place(bare)), ("with \"skin\" it is seen not to", seen_to_fail(skin)), ("the lifted figure differs by the lift alone", lifted_alone(bare, up)), ("the floor lies at 0 in all of them", floor(bare, up, *release, *thinned)), ("the release is cut", smaller(up, release[1])), ("it too differs by the lift alone", lifted_alone(*release)), ("another is thinned", smaller(up, thinned[1], .9)), ("it reaches as far, but for the lift", lifted_alone(*thinned, thinned=True)), ("a thing in the hand is the same", things(home)), ("a lift that makes no sense is refused", refused())):
        faults = list(faults)
        bad += bool(faults)
        print("FAULT" if faults else "OK", question + (": " + ", ".join(faults) if faults else ""))
sys.exit(bad > 0)
