"""Does "under" in parts.json leave out the skin it should, and nothing else? Assembles a made-up figure in a folder of its own: a body in two materials, a skirt with two walls, a shirt of a single sheet with a tape under it, and a sock.

    blender -b --factory-startup --python-exit-code 1 --python check/under.py

Prints OK lines; ends with 1 when something is wrong."""
import bpy, json, math, os, struct, subprocess, sys, tempfile
import numpy as np

TOOL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../tool")
sys.path.insert(0, TOOL)
import vrm


def tube(name, rows, materials, across=40, closed=False):
    """rows: (height, radius, material)."""
    a = np.linspace(0, 2 * math.pi, across, endpoint=False)
    points = [(r * math.cos(k), r * math.sin(k), z) for z, r, _ in rows for k in a]
    n = len(rows)
    faces = [(i * across + j, i * across + (j + 1) % across, (i + 1) % n * across + (j + 1) % across, (i + 1) % n * across + j) for i in range(n if closed else n - 1) for j in range(across)]
    m = bpy.data.meshes.new(name)
    m.from_pydata(points, [], faces)
    for k in materials: m.materials.append(bpy.data.materials.get(k) or bpy.data.materials.new(k))
    for i, p in enumerate(m.polygons): p.material_index, p.use_smooth = rows[i // across][2], True
    bpy.context.collection.objects.link(bpy.data.objects.new(name, m))


def figure(file):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    z = np.linspace(.1, 1.3, 121)
    tube("Body", [(h, .1, int(.7 < h < 1)) for h in z], ["skin", "underlayer"])
    inner, outer = [(h, .105 + .1 * max(.8 - h, 0), 0) for h in np.linspace(.5, 1, 40)], [(h, .108 + .1 * max(.8 - h, 0), 0) for h in np.linspace(1, .5, 40)]
    tube("LowerSkirt", outer[::-1] + inner[::-1], ["skirt"], closed=True)
    tube("UpperSheet", [(h, .104, 0) for h in np.linspace(1.05, 1.25, 20)], ["shirt"])
    tube("LowerSock", [(h, .103, 0) for h in np.linspace(.2, .45, 26)] + [(h, .1005, 0) for h in np.linspace(.45, .2, 26)], ["sock"], closed=True)
    tube("UpperTape", [(h, .102, 0) for h in np.linspace(1.1, 1.2, 11)], ["tape"])
    tube("Head", [(h, .08, 0) for h in np.linspace(1.35, 1.5, 6)], ["skin"])
    bpy.ops.export_scene.gltf(filepath=file, export_format="GLB")


BONES = {"hips": ["", [0, .9, 0]], "spine": ["hips", [0, 1, 0]], "chest": ["spine", [0, 1.1, 0]], "neck": ["chest", [0, 1.3, 0]], "head": ["neck", [0, 1.335, 0]],
         "leftUpperLeg": ["hips", [.05, .85, 0]], "leftLowerLeg": ["leftUpperLeg", [.05, .45, 0]], "leftFoot": ["leftLowerLeg", [.05, .1, 0]],
         "leftUpperArm": ["chest", [.12, 1.25, 0]], "leftLowerArm": ["leftUpperArm", [.3, 1.25, 0]], "leftHand": ["leftLowerArm", [.5, 1.25, 0]]}


def build(home, under, release=None):
    """What the assembly says, and whether it went well."""
    parts = {"name": "Made up", "authors": ["figurewright"], "source": ["body.glb"], "keep": ".", "face": "^Head", "bones": BONES, "expressions": {}, "layers": {}, "unlit": "^$", "edge": [[".", .1]], "outline": [[".", .001]], "moves": [{"parts": "^LowerSkirt", "with": "trunk"}, {"parts": ".", "with": "skin"}]}
    if under is not None: parts["under"] = under
    if release: parts["release"] = release
    json.dump(parts, open(os.path.join(home, "parts.json"), "w"))
    r = subprocess.run([bpy.app.binary_path, "-b", "--factory-startup", "--python-exit-code", "1", "--python", os.path.join(TOOL, "assemble.py"), "--", os.path.join(home, "parts.json"), os.path.join(home, "out.vrm")], capture_output=True, text=True)
    return r.stdout + r.stderr, r.returncode


def corners(file):
    """The points of the clothes and the body: (place, normal, bones, weights) by material, and the height of the middle of every face."""
    g, data = vrm.read_glb(file)[:2]
    def table(i):
        a = g["accessors"][i]; v = g["bufferViews"][a["bufferView"]]; k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        return np.frombuffer(data, {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]], a["count"] * k, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, k)
    points, faces = {}, {}
    for m in g["meshes"]:
        for p in m["primitives"]:
            name, t = g["materials"][p["material"]]["name"], [table(p["attributes"][k]) for k in ("POSITION", "NORMAL", "JOINTS_0", "WEIGHTS_0")]
            if m["name"] == "Face": name = "face " + name
            points[name] = {tuple(np.concatenate([x[i].astype(float) for x in t]).round(5)) for i in range(len(t[0]))}
            faces[name] = np.sort(t[0][table(p["indices"]).ravel()][:, 1].reshape(-1, 3).mean(1))
    return points, faces


def main():
    bad = []
    def ok(what, good, more=""):
        print("OK" if good else "WRONG", what, more)
        if not good: bad.append(what)
    with tempfile.TemporaryDirectory() as home:
        figure(os.path.join(home, "body.glb"))
        source, out, whole = (os.path.join(home, f) for f in ("body.glb", "out.vrm", "out-whole.vrm"))
        before = open(source, "rb").read()
        said, code = build(home, None)
        if code: sys.exit(said[-3000:])
        plain = open(out, "rb").read()
        ok("without the entry there is one file", not os.path.exists(whole))
        said, code = build(home, [{"skin": "^Body", "cloth": "^LowerSkirt", "from": .75, "margin": .03}, {"skin": "^Body", "cloth": "^UpperSheet", "margin": .03}])
        if code: sys.exit(said[-3000:])
        print("\n".join(l for l in said.splitlines() if l.startswith("TRIM")))
        ok("the whole figure is the one without the entry", open(whole, "rb").read() == plain)
        ok("the body's file is as it was", open(source, "rb").read() == before)
        (P, F), (Q, G) = corners(whole), corners(out)
        ok("what stays is unchanged: places, normals, bones, weights", all(Q[m] <= P[m] for m in Q), {m: f"{len(Q[m] - P[m])} of {len(Q[m])} new" for m in Q if Q[m] - P[m]})
        ok("clothes and face lose nothing", all(P[m] == Q[m] for m in P if m not in ("skin", "underlayer")))
        kept, all_ = (np.concatenate([t[m] for m in ("skin", "underlayer")]) for t in (G, F))
        def share(low, high): return ((kept > low) & (kept < high)).sum() / max(((all_ > low) & (all_ < high)).sum(), 1)
        ok("gone: under the skirt from the height asked for, and under the sheet", share(.76, .96) == 0 and share(1.09, 1.21) == 0, (share(.76, .96), share(1.09, 1.21)))
        ok("there: below that height, and the margin at waistband and hem", share(.1, .745) == 1 and share(.985, 1.065) == 1 and share(1.235, 1.3) == 1, (share(.1, .745), share(.985, 1.065), share(1.235, 1.3)))
        skirt = {"skin": "^Body", "cloth": "^LowerSkirt", "from": .75, "margin": .03}
        said, code = build(home, [skirt])
        alone = open(out, "rb").read()
        count = lambda f: sum(len(corners(f)[1][m]) for m in ("skin", "underlayer"))
        said, code = build(home, [skirt], {"margin": .03})
        both = count(os.path.join(home, "out-release.vrm"))
        ok("with a release too the finished file is the same, and the release starts from it", not code and open(out, "rb").read() == alone and both < count(out), (count(whole), count(out), both))
        for what, entry, word in (("an entry that leaves out nothing is reported", {"skin": "^Body", "cloth": "^LowerSkirt", "from": 1.1}, "NOTHING"), ("one that takes everything as well", {"skin": "^UpperTape", "cloth": "^UpperSheet"}, "EVERYTHING")):
            said, code = build(home, [entry])
            ok(what, not code and any(l.startswith("TRIM") and word in l for l in said.splitlines()))
        for key in ("skin", "cloth"):
            said, code = build(home, [{"skin": "^Body", "cloth": "^LowerSkirt", key: "^Trousers"}])
            ok(f"a {key} that no piece has stops the build", code and "no piece is named ^Trousers" in said)
    sys.exit(bool(bad))


main()
