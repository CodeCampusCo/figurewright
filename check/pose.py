"""How a character stands in a test motion, without a browser: where three-vrm, and so the preview, puts each bone.

    python3 check/pose.py moments
    python3 check/pose.py model.vrm places.json [held.json caught.json]

The first prints the moments of each motion that check/pose.sh asks the preview for; the second compares every bone with the places it got, and ends with 1 when one is off; with two more files, also everything on springs, held at each moment and caught in the swing. Needs numpy. The points of the skin are not compared.
Read is what tool/ writes. A file with a part that would come out wrong is refused: see Unread.
Here springs, and with them what follows a joint on one, and the way that a walk covers are left out. What swings is worked out by check/swing.mjs, which needs node: see swung."""
import json, os, shutil, struct, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OFF = .0005      # metres a bone, or a point REACH away from it, may lie elsewhere than in the preview: far under a pixel, far over rounding
REACH = .1
KINDS = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
WIDTHS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


class Unread(ValueError):
    """The file has something that is not read here."""


class Glb:
    """A binary glTF file and its tables of numbers."""
    def __init__(self, file):
        b = open(file, "rb").read()
        n = struct.unpack("<I", b[12:16])[0]
        self.g, self.data, self.read = json.loads(b[20:20 + n]), b[28 + n:], {}
        self.above = {c: i for i, node in enumerate(self.g["nodes"]) for c in node.get("children", [])}

    def table(self, i):
        if i in self.read: return self.read[i]
        a = self.g["accessors"][i]
        wide, kind, r = WIDTHS[a["type"]], KINDS[a["componentType"]], np.zeros((a["count"], WIDTHS[a["type"]]))
        def part(at, kind, count, wide=1):
            v = self.g["bufferViews"][at["bufferView"]]
            if v.get("byteStride", 0) not in (0, wide * np.dtype(kind).itemsize): raise Unread("points laid out in turns")
            return np.frombuffer(self.data, kind, count * wide, v.get("byteOffset", 0) + at.get("byteOffset", 0)).reshape(count, wide)
        if "bufferView" in a: r[:] = part(a, kind, a["count"], wide)
        if "sparse" in a:
            s = a["sparse"]
            r[part(s["indices"], KINDS[s["indices"]["componentType"]], s["count"])[:, 0]] = part(s["values"], kind, s["count"], wide)
        if a.get("normalized"): r /= np.iinfo(kind).max
        self.read[i] = r
        return r

    def own(self, i):
        """A node's place and turn in the node above it."""
        node, m = self.g["nodes"][i], np.eye(4)
        if "matrix" in node: return np.reshape(np.array(node["matrix"], float), (4, 4)).T
        m[:3, :3] = matrix(np.array(node.get("rotation", [0, 0, 0, 1.]))) * node.get("scale", [1, 1, 1])
        m[:3, 3] = node.get("translation", [0, 0, 0])
        return m

    def worlds(self, changed={}):
        """Every node's place and turn in the world; changed: node -> another place and turn than its own."""
        out = {}
        def world(i):
            if i not in out:
                m = changed[i] if i in changed else self.own(i)
                out[i] = world(self.above[i]) @ m if i in self.above else m
            return out[i]
        return np.array([world(i) for i in range(len(self.g["nodes"]))])


def matrix(q):
    """The turn of a quaternion x, y, z, w."""
    x, y, z, w = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def turn(m):
    """A matrix without its scale."""
    r = m[:3, :3] / np.linalg.norm(m[:3, :3], axis=0)
    if np.abs(r.T @ r - np.eye(3)).max() > 1e-3: raise Unread("a bone under a node that is scaled unevenly")
    return r


def between(times, values, t):
    """The value at t: straight between two keys, a quaternion along the shorter arc."""
    t = np.clip(t, times[0], times[-1])
    i = min(max(np.searchsorted(times, t, "right") - 1, 0), max(len(times) - 2, 0))
    if len(times) == 1: return values[0]
    a, b, s = values[i], values[i + 1], (t - times[i]) / (times[i + 1] - times[i])
    if len(a) == 3: return a + (b - a) * s
    if a @ b < 0: b = -b
    angle = np.arccos(min(a @ b / np.linalg.norm(a) / np.linalg.norm(b), 1))
    return a + (b - a) * s if angle < 1e-4 else (np.sin((1 - s) * angle) * a + np.sin(s * angle) * b) / np.sin(angle)


class Clip(Glb):
    """A .vrma file: turns told from the T-pose, in the world's axes, so that they fit any character."""
    def __init__(self, file):
        super().__init__(file)
        self.bones = {b["node"]: name for name, b in self.g["extensions"]["VRMC_vrm_animation"]["humanoid"]["humanBones"].items()}
        self.rest, self.keys = self.worlds(), {}
        a = self.g["animations"][0]
        for c in a["channels"]:
            s = a["samplers"][c["sampler"]]
            if s.get("interpolation", "LINEAR") != "LINEAR": raise Unread(f"{file}: steps between keys that are not straight")
            if c["target"]["node"] in self.bones: self.keys[c["target"]["node"], c["target"]["path"]] = self.table(s["input"])[:, 0], self.table(s["output"])
        self.duration = max(times[-1] for times, _ in self.keys.values())

    def pose(self, t):
        """bone -> its turn; and the place of the hips, in hip heights."""
        turns, hips = {}, None
        for (i, path), (times, values) in self.keys.items():
            v, name, up = between(times, values, t), self.bones[i], self.above.get(i)
            if path == "rotation":
                while up is not None and up not in self.bones and name != "hips": up = self.above.get(up)
                over = turn(self.rest[up]) if up is not None else np.eye(3)
                turns[name] = over @ matrix(v) @ turn(self.rest[i]).T
            elif name == "hips": hips = ((self.rest[up] if up is not None else np.eye(4)) @ [*v, 1])[:3] / self.rest[i][1, 3]
        return turns, hips


def motions(own=False):
    """What motions.json names, by id; with own, what the user has in local/motions instead, but for ids that are taken."""
    folder = "local/motions" if own else "motions"
    file, taken = os.path.join(HERE, "..", folder, "motions.json"), {*HELD, *motions()} if own else {}
    if own and not os.path.exists(file): return {}
    try: return {m["id"]: {**m, "folder": folder} for m in json.load(open(file, encoding="utf-8")) if m["id"] not in taken and not (own and m["id"].startswith("pose*"))}
    except (ValueError, TypeError, KeyError, AttributeError) as e: sys.exit(f"{folder}/motions.json cannot be read: {e!r}")


HELD = ("t-pose", "arms-slanting", "arms-overhead")      # the preview has these besides the motions


def known(id):
    """A motion by its id, one of the user's own too, which are read only for an id that is not the tool's."""
    if m := motions().get(id) or motions(own=True).get(id): return m
    if id.startswith("pose*"): sys.exit("a pose by hand is shown by check/look.py and by the checks that use the preview, such as check/sheet.sh")
    sys.exit(f"no motion {id}; there are {', '.join([*motions(), *motions(own=True)])}")


def clips(id):
    """The files of a motion, each with the seconds that it is played."""
    m = known(id)
    return [(c, f.get("seconds", c.duration)) for f in m["files"] for c in [Clip(os.path.join(HERE, "..", m["folder"], f["file"] + ".vrma"))]]


def moment(id, t):
    """What Clip.pose gives, for a motion: its files one after another. A loop begins again after its end; any other motion holds its last pose."""
    parts = clips(id)
    whole = sum(long for _, long in parts)
    t = t % whole if known(id).get("loop") else min(max(t, 0), whole)
    for c, long in parts:
        if t <= long or c is parts[-1][0]: return c.pose(min(t, c.duration))
        t -= long


def moments(id):
    """Seconds to compare at: some in each file of a motion, close to both sides of each seam, and past the end."""
    out, start = [], 0
    for _, long in clips(id):
        out += [start + long * k for k in (.07, .52, .78)] + [start + long - .01, start + long + .01]
        start += long
    return [*out, start + .4]


def stand(vrm, turns, hips=None):
    """Every node's place and turn in the world, with the bones turned as in Clip.pose."""
    bones, rest, changed = {k: b["node"] for k, b in vrm.g["extensions"]["VRMC_vrm"]["humanoid"]["humanBones"].items()}, vrm.worlds(), {}
    for name, r in turns.items():
        if name not in bones: continue
        i, m = bones[name], vrm.own(bones[name])
        over = turn(rest[vrm.above[i]]) if i in vrm.above else np.eye(3)
        m[:3, :3] = over.T @ r @ over @ m[:3, :3]
        changed[i] = m
    if hips is not None:
        i = bones["hips"]
        m = changed.setdefault(i, vrm.own(i))
        lift = vrm.g["nodes"][i].get("extras", {}).get("lift", 0)      # what of the height is sole is no leg: a squat goes down by the leg alone
        m[:3, 3] = (np.linalg.inv(rest[vrm.above[i]] if i in vrm.above else np.eye(4)) @ [*(hips * (rest[i][1, 3] - lift) + [0, lift, 0]), 1])[:3]
    return vrm.worlds(follow(vrm, changed))


def quaternion(r):
    """A turn as x, y, z, w, the largest of them positive."""
    x, y, z = np.diag(r)
    four = np.array([[1 + x - y - z, r[0, 1] + r[1, 0], r[0, 2] + r[2, 0], r[2, 1] - r[1, 2]], [r[0, 1] + r[1, 0], 1 - x + y - z, r[1, 2] + r[2, 1], r[0, 2] - r[2, 0]],
                     [r[0, 2] + r[2, 0], r[1, 2] + r[2, 1], 1 - x - y + z, r[1, 0] - r[0, 1]], [r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1], 1 + x + y + z]])
    q = four[np.diag(four).argmax()]
    return q / np.linalg.norm(q)


def rolled(r, axis):
    """What a turn does round an axis, as an angle: the rest of it only tips the axis over."""
    q = quaternion(r)
    if r @ axis @ axis + 1 < 1e-8:      # tipped right over: three-vrm takes it back round this line, and the angle hangs on which
        x, y, z = -axis
        a, b = np.array([-y, x, 0] if abs(x) > abs(z) else [0, -z, y]), q[:3]
        q = np.array([*(a * q[3] + np.cross(a, b)), -a @ b])
    return 2 * np.arctan2(q[:3] @ axis, q[3])


def follow(vrm, changed):
    """changed, and with it every node that takes a share of another's roll or of its whole turn, or points at another (VRMC_node_constraint). One may follow another that itself follows: each comes after what it waits for."""
    out, told = dict(changed), {}
    for i, node in enumerate(vrm.g["nodes"]):
        c = node.get("extensions", {}).get("VRMC_node_constraint", {}).get("constraint")
        if c is None: continue
        if len(c) != 1 or next(iter(c)) not in ("roll", "rotation", "aim"): raise Unread("a constraint that is no roll, no rotation and no aim")
        told[i] = next(iter(c.items()))
    def first(i):      # which of them have to stand before it: those that carry it, what it follows, and those that carry that
        for j in (vrm.above.get(i), told[i][1]["source"]):
            while j is not None:
                if j in told: yield j
                j = vrm.above.get(j)
    waits, order = {i: {*first(i)} for i in told}, []
    while ready := [i for i, w in waits.items() if not w & waits.keys()]:
        order += ready
        for i in ready: del waits[i]
    if waits: raise Unread("joints that follow each other round")
    for i in order:
        kind, c = told[i]
        own = vrm.own(i)
        if kind == "aim":
            now = vrm.worlds(out)
            mine = turn(now[vrm.above[i]]) @ turn(own) if i in vrm.above else turn(own)
            a, b = mine[:, "XYZ".index(c["aimAxis"][-1])] * (1 if c["aimAxis"].startswith("Positive") else -1), now[c["source"]][:3, 3] - now[i][:3, 3]
            b = b / np.linalg.norm(b)
            about, far = np.cross(a, b), np.linalg.norm(np.cross(a, b))
            if far < 1e-9 and a @ b < 0: raise Unread("a joint that would have to turn right round")
            half = np.arctan2(far, a @ b) * c.get("weight", 1) / 2
            if far > 1e-9: own[:3, :3] = own[:3, :3] @ matrix(np.array([*(mine.T @ about / far * np.sin(half)), np.cos(half)]))
            out[i] = own
            continue
        source = vrm.own(c["source"])
        if kind == "rotation":      # told in the space of the node itself, so that only its share of the source's turn from rest counts
            q = quaternion(turn(source).T @ turn(out.get(c["source"], source)))
            far = np.linalg.norm(q[:3])
            half = np.arctan2(far, q[3])
            if half > np.pi / 2: half -= np.pi      # a share is taken on the shorter way
            half *= c.get("weight", 1)
            if far > 1e-9: own[:3, :3] = own[:3, :3] @ matrix(np.array([*(q[:3] / far * np.sin(half)), np.cos(half)]))
            out[i] = own
            continue
        axis, mine = np.eye(3)["XYZ".index(c["rollAxis"])], turn(own)
        angle = rolled(mine.T @ turn(out.get(c["source"], source)) @ turn(source).T @ mine, axis)
        if abs(angle) > np.pi: angle -= np.sign(angle) * 2 * np.pi      # a share is taken on the shorter way
        half = angle * c.get("weight", 1) / 2
        own[:3, :3] = own[:3, :3] @ matrix(np.array([*(axis * np.sin(half)), np.cos(half)]))
        out[i] = own
    return out


def apart(here, there):
    """How far a joint stands from where the preview has it, there: 16 numbers, column by column. In metres, at its own place or REACH beside it, where a turn shows."""
    return float(np.linalg.norm((here - np.reshape(there, (4, 4)).T)[:3] @ np.array([[0, 0, 0, 1], [REACH, 0, 0, 1], [0, REACH, 0, 1], [0, 0, REACH, 1]]).T, axis=0).max())


def on_springs(vrm):
    """The nodes that stand otherwise once springs swing: their joints, what hangs from those, and what follows or is carried by any of them."""
    on, nodes = {j["node"] for s in vrm.g["extensions"].get("VRMC_springBone", {}).get("springs", []) for j in s["joints"]}, vrm.g["nodes"]
    follows = {i: next(iter(c.values()))["source"] for i, n in enumerate(nodes) for c in [n.get("extensions", {}).get("VRMC_node_constraint", {}).get("constraint")] if c}
    while more := {i for i in range(len(nodes)) if i not in on and {vrm.above.get(i), follows.get(i)} & on}: on |= more
    return on


def swung(file, asked, always=False):
    """What stand gives, with everything on springs hanging or swinging as in the preview, for each thing asked of check/swing.mjs. None where that cannot be had; it says why. always: a file without springs too, for a pose that only the preview knows."""
    if not always and not Glb(file).g["extensions"].get("VRMC_springBone", {}).get("springs"): why = "the file has no springs"
    elif not shutil.which("node"): why = "node is not on PATH"
    else:
        r = subprocess.run(["node", os.path.join(HERE, "swing.mjs"), file], input=json.dumps(asked), capture_output=True, text=True)
        if r.returncode == 0:
            if r.stderr: print(r.stderr.strip())
            return np.array(json.loads(r.stdout)).reshape(len(asked), -1, 4, 4).transpose(0, 1, 3, 2)
        if r.returncode != 3: sys.exit(f"check/swing.mjs failed: {r.stderr.strip()[-600:]}")
        why = r.stderr.strip()
    print(f"Skirts and long hair do not swing here: {why}")


if __name__ == "__main__":
    if sys.argv[1:] == ["moments"]: sys.exit(print(json.dumps({id: moments(id) for id in motions()})))
    if len(sys.argv) not in (3, 5): sys.exit(__doc__)
    vrm, bad = Glb(sys.argv[1]), 0
    bones = vrm.g["extensions"]["VRMC_vrm"]["humanoid"]["humanBones"]
    names = {n.get("name"): i for i, n in enumerate(vrm.g["nodes"])}
    swings = on_springs(vrm)
    for id, moments in json.load(open(sys.argv[2])).items():
        far = []
        for t, places in moments:
            now = stand(vrm, *moment(id, t))
            for b, m in places.items():
                i = bones[b]["node"] if b in bones else names[b]
                if i in swings: continue      # those are compared below, with the springs
                far.append((apart(now[i], m), b, t))
        d, b, t = max(far)
        bad += d > OFF
        print("OFF" if d > OFF else "OK", f"{id}: {len(moments)} moments, {len(far)} bones and joints that follow them, at most {1000 * d:.3f} mm, {b} at {t:.2f} s")
    for how, file in zip(("held", "caught"), sys.argv[3:]):
        there = json.load(open(file))
        here = swung(sys.argv[1], [{"motion": id, "t": t, "caught": how == "caught"} for id, all_ in there.items() for t, _ in all_])
        if here is None: break
        here = iter(here)
        for id, all_ in there.items():
            far = [(apart(now[names[n]], at), n, t) for (t, places), now in zip(all_, here) for n, at in places.items()]
            d, n, t = max(far)
            bad += d > OFF
            print("OFF" if d > OFF else "OK", f"{id}, {how}: {len(all_)} moments, {len(far)} joints on springs or following others, at most {1000 * d:.3f} mm, {n} at {t:.2f} s")
    sys.exit(bad > 0)
