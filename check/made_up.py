"""A made-up figure with hair and clothes on springs of many kinds, to try the checks on something that no character here has.

    python3 check/made_up.py out.vrm

A skirt to the ankle on 14 chains, hair to the hips without a centre, a ponytail on one heavy chain whose joints are turned, an earring, and a band that hardly comes to rest; spheres and capsules push them. To compare it with the preview, save it as characters/<name>/out/<name>.vrm, write {"layers": {}, "unlit": "."} into characters/<name>/parts.json and the name into the list in characters/index.json, and run check/pose.sh <name>. Needs numpy."""
import json, struct, sys
import numpy as np

BONES = {"hips": (None, 0, .9, 0), "spine": ("hips", 0, 1, 0), "chest": ("spine", 0, 1.15, 0), "neck": ("chest", 0, 1.35, 0), "head": ("neck", 0, 1.42, 0)}
for side, x in (("left", 1), ("right", -1)):
    for above, *limb in (("hips", ("UpperLeg", .08, .86), ("LowerLeg", .08, .47), ("Foot", .08, .08)), ("chest", ("UpperArm", .16, 1.3), ("LowerArm", .4, 1.3), ("Hand", .62, 1.3))):
        for name, far, up in limb:
            BONES[side + name] = (above, x * far, up, 0)
            above = side + name


class Figure:
    def __init__(self):
        self.nodes, self.world, self.colliders, self.groups, self.springs, self.parts, self.data, self.views, self.accessors = [], [], [], {}, [], [], b"", [], []
        self.bone = {}
        self.shapes = {}      # part of the list -> for each shape how far its points move and their normals change
        for name, (above, *at) in BONES.items(): self.bone[name] = self.node(name, self.bone.get(above), at)

    def node(self, name, above, at, turn=np.eye(3)):
        m = np.eye(4)
        m[:3, :3], m[:3, 3] = turn, at
        own = np.linalg.inv(self.world[above]) @ m if above is not None else m
        self.nodes.append({"name": name, "matrix": own.T.ravel().tolist()})
        self.world.append(m)
        if above is not None: self.nodes[above].setdefault("children", []).append(len(self.nodes) - 1)
        return len(self.nodes) - 1

    def push(self, group, bone, radius, at, to=None):
        """What pushes: a sphere, or with to a capsule. Places in the world."""
        own = lambda p: (np.array(p) - self.world[self.bone[bone]][:3, 3]).tolist()
        self.colliders.append({"node": self.bone[bone], "shape": {"capsule": {"offset": own(at), "radius": radius, "tail": own(to)}} if to else {"sphere": {"offset": own(at), "radius": radius}}})
        self.groups.setdefault(group, []).append(len(self.colliders) - 1)

    def chain(self, name, bone, points, pushed_by=(), centre=None, turn=np.eye(3), **set_):
        above, made = self.bone[bone], []
        for i, p in enumerate(points): made.append(above := self.node(f"{name}_{i}", above, p, turn))
        self.springs.append({"name": name, "joints": [{"node": n, "gravityDir": [0, -1, 0], **set_} for n in made], **({"colliderGroups": [list(self.groups).index(g) for g in pushed_by]} if pushed_by else {}), **({"center": self.bone[centre]} if centre else {})})
        return made

    def roll(self, name, bone, at, source, share, kind="roll", axis="X"):
        """A joint that turns with a share of another bone's roll, or with kind "rotation" of its whole turn, or with "aim" points its axis at it."""
        i = self.node(name, self.bone[bone], at)
        self.nodes[i]["extensions"] = {"VRMC_node_constraint": {"specVersion": "1.0", "constraint": {kind: {"source": self.bone[source], "weight": share, **({kind + "Axis": axis} if kind != "rotation" else {})}}}}
        return i

    def tube(self, mesh, rows, across=16):
        """rows: middle, radius, {node: share} from one end to the other."""
        a = np.linspace(0, 2 * np.pi, across, endpoint=False)
        points = np.vstack([np.array(at) + r * np.c_[np.sin(a), 0 * a, np.cos(a)] for at, r, _ in rows])
        self.sheet(mesh, points, np.vstack([np.c_[np.sin(a), 0 * a, np.cos(a)]] * len(rows)), [w for *_, w in rows for _ in a], len(rows), across)

    def sheet(self, mesh, points, normals, weights, down, across):
        i, j = np.meshgrid(np.arange(down - 1), np.arange(across), indexing="ij")
        a, b = i * across + j, i * across + (j + 1) % across
        self.parts.append((mesh, points, normals, weights, np.stack([a, a + across, b, b, a + across, b + across], -1).ravel()))

    def table(self, values, kind, shape):
        values = np.asarray(values, kind)
        self.views.append({"buffer": 0, "byteOffset": len(self.data), "byteLength": values.nbytes})
        self.data += values.tobytes()
        self.accessors.append({"bufferView": len(self.views) - 1, "componentType": {"<f4": 5126, "<u2": 5123, "<u4": 5125}[kind], "type": shape, "count": len(values), **({"min": values.min(0).tolist(), "max": values.max(0).tolist()} if shape == "VEC3" else {})})
        return len(self.accessors) - 1

    def save(self, file):
        """mesh names are "<node>/<material>"."""
        meshes, materials = {}, []
        joints = list(range(len(self.nodes)))
        for i, (mesh, points, normals, weights, faces) in enumerate(self.parts):
            node, material = mesh.split("/")
            if material not in materials: materials.append(material)
            four = [(list(w.items()) + [(0, 0)] * 4)[:4] for w in weights]
            meshes.setdefault(node, []).append({"material": materials.index(material), "indices": self.table(faces, "<u4", "SCALAR"), "attributes": {"POSITION": self.table(points, "<f4", "VEC3"), "NORMAL": self.table(normals, "<f4", "VEC3"), "JOINTS_0": self.table([[n for n, _ in f] for f in four], "<u2", "VEC4"), "WEIGHTS_0": self.table([[s for _, s in f] for f in four], "<f4", "VEC4")}, **({"targets": [{"POSITION": self.table(p, "<f4", "VEC3"), "NORMAL": self.table(n, "<f4", "VEC3")} for p, n in self.shapes[i]]} if i in self.shapes else {})})
        inverse = self.table([np.linalg.inv(m).T.ravel() for m in self.world], "<f4", "MAT4")
        nodes = self.nodes + [{"name": n, "mesh": i, "skin": 0} for i, n in enumerate(meshes)]
        colour = {"skin": [.9, .7, .6, 1], "skirt": [.1, .2, .5, 1], "hair": [.2, .1, .1, 1], "coat": [.4, .3, .1, 1]}
        g = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0, *range(len(joints), len(nodes))]}], "nodes": nodes, "meshes": [{"primitives": p} for p in meshes.values()], "skins": [{"joints": joints, "inverseBindMatrices": inverse}],
             "materials": [{"name": m, "pbrMetallicRoughness": {"baseColorFactor": colour[m]}} for m in materials], "buffers": [{"byteLength": len(self.data)}], "bufferViews": self.views, "accessors": self.accessors, "extensionsUsed": ["VRMC_vrm", "VRMC_springBone", *(["VRMC_node_constraint"] if any("extensions" in n for n in self.nodes) else [])],
             "extensions": {"VRMC_vrm": {"specVersion": "1.0", "meta": {"name": "Made up", "authors": ["figurewright"], "licenseUrl": "https://vrm.dev/licenses/1.0/"}, "humanoid": {"humanBones": {b: {"node": n} for b, n in self.bone.items()}}, "expressions": {"preset": {}}},
                            "VRMC_springBone": {"specVersion": "1.0", "colliders": self.colliders, "colliderGroups": [{"name": n, "colliders": c} for n, c in self.groups.items()], "springs": self.springs}}}
        head = json.dumps(g).encode()
        head += b" " * (-len(head) % 4)
        self.data += b"\0" * (-len(self.data) % 4)
        open(file, "wb").write(b"glTF" + struct.pack("<II", 2, 28 + len(head) + len(self.data)) + struct.pack("<I", len(head)) + b"JSON" + head + struct.pack("<I", len(self.data)) + b"BIN\0" + self.data)


def wide_skirt(f, start, chains, fine, joints):
    """A skirt to the ankle; each point goes with the two chains beside it."""
    b = f.bone
    levels, round_ = np.linspace(start, .1, joints), np.arange(chains) * 2 * np.pi / chains
    wide = lambda y: .15 + .16 * (.96 - y) / .86
    curtain = [f.chain(f"skirt{i}", "hips", [(wide(y) * np.sin(a), y, wide(y) * np.cos(a)) for y in levels], ["legs"], "hips", hitRadius=.012, stiffness=1.2, gravityPower=.5, dragForce=.5) for i, a in enumerate(round_)]
    heights, across = np.linspace(.96, .1, 39 * fine + 1), 4 * chains * fine
    points, out, weights = [], [], []
    for y in heights:
        for k in range(across):
            a, i, s = k * 2 * np.pi / across, k // (4 * fine), k % (4 * fine) / 4 / fine
            points.append((wide(y) * np.sin(a), y, wide(y) * np.cos(a)))
            out.append((np.sin(a), 0, np.cos(a)))
            d = (levels[0] - y) / (levels[0] - levels[1])
            j, u = int(np.clip(np.floor(d), 0, joints - 2)), float(np.clip(d - np.clip(np.floor(d), 0, joints - 2), 0, 1))
            weights.append({b["hips"]: 1} if d <= 0 else {n: w for c, q in ((i, 1 - s), ((i + 1) % chains, s)) for n, w in ((curtain[c][max(j - 1, 0)], q * (1 - u) * (j > 0)), (curtain[c][j], q * (u if j else 1))) if w > 0})
    f.sheet("Clothes/skirt", np.array(points), np.array(out), weights, len(heights), across)


def snug(f, how):
    rows, a = np.linspace(.96, .5, 24), np.linspace(0, 2 * np.pi, 48, endpoint=False)
    points = np.array([(.17 * np.sin(k), y, .1 * np.cos(k)) for y in rows for k in a])
    weights = []
    for x, y, _ in points:
        leg, left = 0 if how == "stiff" else np.clip((.91 - y) / .1, 0, 1), np.clip(.5 + x / .1, 0, 1)
        weights.append({f.bone["hips"]: 1 - leg, f.bone["leftUpperLeg"]: leg * left, f.bone["rightUpperLeg"]: leg * (1 - left)})
    f.sheet("Clothes/skirt", points, np.array([(np.sin(k), 0, np.cos(k)) for _ in rows for k in a]), weights, len(rows), len(a))


def figure(start=.88, chains=14, tight=None, fine=1, joints=7, wider=0):
    """start: the height at which the skirt's chains begin. tight: instead a tight skirt to the knee without chains, that moves with the legs, or, "stiff", with the hips alone. fine: how many times finer skin and skirt are made. joints: of each chain of the skirt; wider: by how much what pushes it is wider than the legs."""
    f = Figure()
    b = f.bone
    f.push("head", "head", .1, (0, 1.52, 0))
    f.push("trunk", "chest", .11, (-.05, 1.25, 0), (.05, 1.25, 0))
    f.push("trunk", "hips", .12, (0, .92, 0))
    for side, x in (("left", .08), ("right", -.08)):
        f.push("legs", side + "UpperLeg", .075 + wider, (x, .84, 0), (x, .47, 0))
        f.push("legs", side + "LowerLeg", .055 + wider, (x, .47, 0), (x, .1, 0))
    # the body: trunk, head, legs, arms
    f.tube("Body/skin", [((0, y, 0), r, {b[n]: 1}) for y, r, n in ((.84, .13, "hips"), (.95, .115, "hips"), (1.05, .11, "spine"), (1.2, .12, "chest"), (1.33, .1, "chest"), (1.36, .045, "neck"), (1.42, .045, "neck"))][::-1])
    f.tube("Face/skin", [((0, 1.52 + .1 * np.cos(a), 0), .1 * np.sin(a) + 1e-4, {b["head"]: 1}) for a in np.linspace(0, np.pi, 9)])
    for side, x in (("left", .08), ("right", -.08)):
        rows = []
        for y in np.linspace(.88, .06, 27 * fine + 1):
            hip, knee, ankle = (np.clip((at + .05 - y) / .1, 0, 1) for at in (.86, .47, .08))
            rows.append(((x, y, 0), .045 + .03 * (y - .06) / .82, {b["hips"]: 1 - hip, b[side + "UpperLeg"]: hip * (1 - knee), b[side + "LowerLeg"]: knee * (1 - ankle), b[side + "Foot"]: ankle}))
        f.tube("Body/skin", rows, 16 * fine)
    if tight: snug(f, tight)
    else: wide_skirt(f, start, chains, fine, joints)
    # hair to the hips, in strands behind and beside the head
    turned = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0.]])
    for i, a in enumerate(np.radians([90, 125, 160, 200, 235, 270])):
        line = [(.12 * np.sin(a), y, .12 * np.cos(a)) for y in np.linspace(1.55, .95, 9)]
        f.tube("Hair/hair", [(p, .02, {n: 1}) for p, n in zip(line, f.chain(f"hair{i}", "head", line, ["head", "trunk"], hitRadius=.01, stiffness=.3, gravityPower=.1, dragForce=.3))], 6)
    for name, line, more in (
            ("ponytail", [(0, 1.6, -.11), (0, 1.58, -.2), (0, 1.45, -.24), (0, 1.3, -.24), (0, 1.15, -.24)], {"pushed_by": ["trunk"], "turn": turned, "hitRadius": .03, "stiffness": .8, "gravityPower": 1.5, "dragForce": .2}),
            ("earring", [(.105, 1.5, 0), (.105, 1.485, 0), (.105, 1.46, 0)], {"hitRadius": 0, "stiffness": .05, "gravityPower": 1, "dragForce": .05}),
            ("band", [(-.13, 1.3, .1), (-.13, 1.1, .12), (-.13, .8, .12)], {"centre": "chest", "hitRadius": .01, "stiffness": .01, "gravityPower": .01, "dragForce": .02})):
        f.tube("Hair/hair" if name == "ponytail" else "Clothes/skirt", [(p, .004 if name == "earring" else .015, {n: 1}) for p, n in zip(line, f.chain(name, "head" if name != "band" else "chest", line, **more))], 6)
    return f


if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    figure().save(sys.argv[1])
