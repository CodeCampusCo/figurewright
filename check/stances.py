"""A character in the poses of motions/poses.json, which test its joints, without a browser.

    python3 check/stances.py model.vrm folder [pose ...]

For each pose one picture of the whole figure, <pose>.png, and one close to each joint that it tests, <pose>-<place>.png: from eight sides, half-way into the pose in the two rows above, fully in it in the two below. form.md is for the one who judges them. Printed for each place is how many times its length the most stretched edge there has, half-way and in full: a place far above the others has points that hang on a wrong bone. It only says where to look. Needs numpy. Springs are left out: a skirt or long hair that swings hangs stiff here, so legs may pass through it. Judge those in the preview's motions."""
import json, os, sys
import numpy as np
import look, pose
from look import draw
from mends import IMPORTANT

NEAR, HAIR = .075, .002      # shares of the height: how far round a joint edges are measured, and the shortest edge that is. Chosen
FORM = """# Do the joints hold?

For somebody who did not build the figure. In each picture the two rows above are half-way into the pose, the two below fully in it, from eight sides. Beside them you need the drawing of the character as it will be dressed.

First mark the places that the clothes will cover, with a yes under Covered, so that no time is lost on them. Then give every place one word for each:

- `clean`: nothing wrong.
- `small`: a fault that shows only in the close picture, not in the picture of the whole figure.
- `plain`: a fault that shows with the whole figure in the picture: a tear, a hole, skin through cloth, a spike, a dark fleck, a limb pinched thin.

An important place passes half-way when `clean`, and in full when `clean` or `small`. Other places pass with `clean` or `small`. `plain` never passes. What none of the eight sides shows is a blind spot, and is not judged here. Say what you see and from which side. Below the table name the three weakest points, in every case, even if every place passes. Skirts and long hair that swing hang stiff here, so legs and arms may pass through them: that is no fault, and is judged in the motions of the preview instead.

A covered place on the bare body passes like a blind spot. If its shape would show through the clothes, as a pit or a break in the outline does, note it with its word: it is not mended now but judged again on the dressed figure, because the clothes move as the skin under them does. Once the character is dressed the whole set is judged again, and that counts.

Examples: a pit on top of the shoulder when the arm is raised is `plain`; the tip of an elbow that looks cut off square at 140 degrees is `small`, and so is a belly pressed in steps in a squat.

| Pose | Place | Important | Covered | Half-way | In full | What is seen, from which side |
|---|---|---|---|---|---|---|
"""


def poses(): return {p["id"]: p for p in json.load(open(os.path.join(pose.HERE, "../motions/poses.json")))}


def turned(turns):
    """The turns of one bone as a quaternion, the first done first, about the axes of the T-pose: x to the character's left, y up, z forward."""
    q = np.array([0, 0, 0, 1.])
    for axis, degrees in turns:
        a = np.radians(degrees) / 2
        x, w = np.eye(3)["xyz".index(axis)] * np.sin(a), np.cos(a)
        q = np.array([*(w * q[:3] + q[3] * x + np.cross(x, q[:3])), w * q[3] - x @ q[:3]])
    return q


def stance(id, share=1):
    """bone -> its turn, that share of the way from standing. Each turn is shared out by its own degrees: sharing out the finished rotation would bend an elbow sideways on the way."""
    a, b, out = poses()["stand"]["turns"], poses()[id]["turns"], {}
    for bone in {**a, **b}:
        start, turns = dict(a.get(bone, [])), b.get(bone, [])
        turns = [[axis, 0] for axis in start if axis not in dict(turns)] + turns
        out[bone] = pose.matrix(turned([(axis, (1 - share) * start.pop(axis, 0) + share * degrees) for axis, degrees in turns]))
    return out


def grounded(vrm, turns):
    """Every node's place in the world, with the lowest point of the figure on the floor."""
    stood = pose.stand(vrm, turns)
    stood[:, 1, 3] += max(points[:, 1].max() for points, *_ in vrm.face({}, 0, 0, stood))
    return stood


def stretched(vrm, stood, bone):
    """The longest an edge near a bone's joint has grown, in times its own length. Edges of a hair's breadth are left out."""
    rest = vrm.worlds()[vrm.g["extensions"]["VRMC_vrm"]["humanoid"]["humanBones"][bone]["node"]][:3, 3]
    tall, most = vrm.box(np.vstack([vrm.table(p["attributes"]["POSITION"]) for _, p in vrm.parts]))[1][1], 1
    for i, p in vrm.parts:
        points, faces = vrm.table(p["attributes"]["POSITION"]), vrm.table(p["indices"])[:, 0].astype(int).reshape(-1, 3)
        faces = faces[np.linalg.norm(points[faces].mean(1) - rest, axis=1) < NEAR * tall]
        if not len(faces): continue
        h, edges = vrm.held(i, p, stood), np.vstack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
        now = np.einsum("pij,pj->pi", h[:, :3, :3], points) + h[:, :3, 3]
        before, after = (np.linalg.norm(q[edges[:, 0]] - q[edges[:, 1]], axis=1) for q in (points, now))
        long = before > HAIR * tall
        if long.any(): most = max(most, (after[long] / before[long]).max())
    return most


if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    file, out, wanted = sys.argv[1], sys.argv[2], sys.argv[3:] or list(poses())
    if unknown := set(wanted) - set(poses()): sys.exit(f"no pose {', '.join(unknown)}; there are {', '.join(poses())}")
    draw.LIGHT = np.array([-.12, -.35, .93])
    vrm, form = look.Vrm(file), FORM
    bones = vrm.g["extensions"]["VRMC_vrm"]["humanoid"]["humanBones"]
    os.makedirs(out, exist_ok=True)
    note = os.path.join(out, "form.md")
    if os.path.exists(note): os.remove(note)      # it would stand beside pictures of another build if this run stopped half-way
    for id in wanted:
        p = poses()[id]
        stood = [grounded(vrm, stance(id, share)) for share in (.5, 1)]
        for place, bone in {"": None, **p["look"]}.items():
            if bone and bone not in bones:
                form += f"| {p['name']} | {place} | | | not there | not there | the figure has no {bone} |\n"
                continue
            name = "-".join([id, *place.split()]) + ".png"
            draw.save(np.vstack([look.row(vrm, s, sides, bone) for s in stood for sides in look.SIDES]), os.path.join(out, name))
            if place: form += f"| {p['name']} | {place} | {'yes' if place.split()[-1] in IMPORTANT else ''} | | | | |\n"
        print(f"{id}:", ", ".join(f"{place} {stretched(vrm, stood[0], bone):.1f} {stretched(vrm, stood[1], bone):.1f}" for place, bone in p["look"].items() if bone in bones), flush=True)
    open(note, "w").write(form)
