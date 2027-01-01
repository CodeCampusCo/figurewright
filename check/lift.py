"""Lets the shoulder bone rise with the arm, in a motion or a pose. The arm keeps its direction and its roll: the upper arm is turned back by as much.

    python3 check/lift.py in.vrma out.vrma      one motion
    python3 check/lift.py set                   the extra set in motions/: <file>_lifted.vrma, and <id>-lifted in motions.json and poses.json

The bone rises by lift(rise) degrees, rise being the arm's angle above hanging, and comes forward by FORWARD of the arm's angle forward. Where it is turned that far already nothing is added; what it is turned the other way stays. Needs numpy."""
import json, os, re, struct, sys
import numpy as np
import pose, stances

FROM, TOP, BEND, FORWARD = 30, 40, 1.6, .2      # chosen by eye beside photographs: nothing up to FROM degrees above hanging, TOP with the arm straight up, on a curve of the power BEND
RATE = 30      # keys in a second, chosen
MOTIONS = os.path.join(pose.HERE, "../motions")
SIDES = ("left", 1), ("right", -1)


def lift(rise): return TOP * (max(rise - FROM, 0) / (180 - FROM)) ** BEND


def angles(v, s):
    """A bone's direction: degrees above level, and forward of straight out to its side."""
    return np.degrees(np.arcsin(np.clip(v[1], -1, 1))), np.degrees(np.arctan2(v[2], s * v[0]))


def missing(shoulder, arm, s):
    """What the shoulder bone gets on top, degrees up and forward, and where it is now."""
    d, v = shoulder @ arm @ [s, 0, 0], shoulder @ [s, 0, 0]
    (above, ahead), (up, before) = angles(d, s), angles(v, s)
    ahead = max(min(ahead, 120, 4 * (180 - ahead)), 0) * np.hypot(d[0], d[2])      # hanging, upright or behind the back an arm points nowhere forward; from 150 degrees on, further than an arm goes, it fades, so that nothing snaps
    return max(lift(90 + above) - max(up, 0), 0), max(FORWARD * ahead - max(before, 0), 0), up, before


def lifted(turns):
    """bone -> its turn, as pose.moment and stances.stance give them, with the shoulders lifted."""
    about, out = lambda axis, degrees: pose.matrix(stances.turned([(axis, degrees)])), dict(turns)
    for side, s in SIDES:
        S, U = (turns.get(side + bone, np.eye(3)) for bone in ("Shoulder", "UpperArm"))
        up, ahead, _, before = missing(S, U, s)
        now = about("y", -s * (before + ahead)) @ about("z", s * up) @ about("y", s * before) @ S
        out[side + "Shoulder"], out[side + "UpperArm"] = now, now.T @ S @ U
    return out


def motion(file, to):
    """The same file, but for the keys that turn shoulders and upper arms."""
    clip, b = pose.Clip(file), open(file, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    g, blob = json.loads(b[20:20 + n]), bytearray(b[28 + n:])
    a, node = g["animations"][0], {name: i for i, name in clip.bones.items()}
    if lacking := [side + bone for side, _ in SIDES for bone in ("Shoulder", "UpperArm") if side + bone not in node]: sys.exit(f"{file} can not be lifted: it has no {' and no '.join(lacking)}")
    def put(v, kind):
        blob.extend(b"\0" * (-len(blob) % 4))
        g["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": v.nbytes})
        blob.extend(v.tobytes())
        g["accessors"].append({"bufferView": len(g["bufferViews"]) - 1, "componentType": 5126, "count": len(v), "type": kind, **({"min": [float(v.min())], "max": [float(v.max())]} if kind == "SCALAR" else {})})
        return len(g["accessors"]) - 1
    for side, _ in SIDES:
        two = [side + "Shoulder", side + "UpperArm"]
        keys = np.concatenate([clip.keys[node[bone], "rotation"][0] for bone in two if (node[bone], "rotation") in clip.keys] or [np.zeros(1)])      # an arm that is never turned stands as in the T-pose
        times = np.unique(np.concatenate([keys, np.arange(keys.min(), keys.max(), 1 / RATE)]).astype("<f4"))
        turns, at = [lifted(clip.pose(t)[0]) for t in times], put(times, "SCALAR")
        for bone in two:
            i = node[bone]
            above = clip.above.get(i)
            while above is not None and above not in clip.bones: above = clip.above.get(above)
            over, rest = np.eye(3) if above is None else pose.turn(clip.rest[above]), pose.turn(clip.rest[i])
            q = np.array([pose.quaternion(over.T @ t[bone] @ rest) for t in turns])
            for j in range(1, len(q)):
                if q[j] @ q[j - 1] < 0: q[j] *= -1
            a["samplers"].append({"input": at, "output": put(q.astype("<f4"), "VEC4"), "interpolation": "LINEAR"})
            a["channels"] = [c for c in a["channels"] if (c["target"]["node"], c["target"]["path"]) != (i, "rotation")] + [{"sampler": len(a["samplers"]) - 1, "target": {"node": i, "path": "rotation"}}]
    blob.extend(b"\0" * (-len(blob) % 4))
    g["buffers"][0]["byteLength"] = len(blob)
    j = json.dumps(g, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    open(to, "wb").write(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(blob)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(blob), b"BIN\0") + blob)


def posed(p):
    """A pose of poses.json lifted, in degrees like the rest, or None where nothing is missing."""
    turns, changed = dict(p["turns"]), False
    for side, s in SIDES:
        S, U = turns.get(side + "Shoulder", []), turns.get(side + "UpperArm", [])
        up, ahead, mine, before = missing(*(pose.matrix(stances.turned(t)) for t in (S, U)), s)
        if up + ahead < .5: continue
        z, y = round(float(s * (mine + up)), 1), round(float(-s * (before + ahead)), 1)
        first = [[axis, 0] for axis in dict(stances.poses()["stand"]["turns"][side + "UpperArm"]) if axis not in dict(U)]      # half-way it fades first, as in the old pose, before the turns that take the lift back
        turns[side + "Shoulder"], turns[side + "UpperArm"], changed = [["z", z], ["y", y]], [*first, *U, *S, ["y", -y], ["z", -z]], True
    return {"id": p["id"] + "-lifted", "name": p["name"] + ", lifted", "of": p["id"], "look": p["look"], "turns": turns} if changed else None


def extra():
    """Writes the whole set anew, after the old entries, which stay as they are."""
    line = json.dumps
    def write(name, new):
        file = os.path.join(MOTIONS, name)
        old = open(file, encoding="utf-8").read()
        all_ = ",\n".join([re.split(r',\n \{"id": "[^"]+-lifted"', old)[0].rstrip().removesuffix("]").rstrip(), *new]) + "\n]\n"
        if json.loads(all_) != [e for e in json.loads(old) if "of" not in e] + [json.loads(text) for text in new]: sys.exit(f"{name} is left as it was: put each entry on a line of its own, laid out as in the repo, and new ones before the lifted ones")
        open(file, "w", encoding="utf-8").write(all_)
    motions = []
    for m in pose.motions().values():
        if "of" in m: continue
        for f in m["files"]: motion(os.path.join(MOTIONS, f["file"] + ".vrma"), os.path.join(MOTIONS, f["file"] + "_lifted.vrma"))
        m = {k: v for k, v in m.items() if k not in ("group", "folder")}      # the preview has one button for both
        motions.append({**m, "id": m["id"] + "-lifted", "name": m["name"] + ", lifted", "of": m["id"], "files": [{**f, "file": f["file"] + "_lifted"} for f in m["files"]]})
    write("motions.json", [" " + line(m) for m in motions])
    poses = [q for p in stances.poses().values() if "of" not in p and (q := posed(p))]
    write("poses.json", [" " + line({k: v for k, v in p.items() if k != "turns"})[:-1] + ',\n  "turns": {' + ",\n            ".join(f"{line(bone)}: {line(t)}" for bone, t in p["turns"].items()) + "}}" for p in poses])


if __name__ == "__main__":
    if sys.argv[1:] == ["set"]: extra()
    elif len(sys.argv) == 3: motion(*sys.argv[1:])
    else: sys.exit(__doc__)
