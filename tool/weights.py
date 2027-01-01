"""How much each bone moves each point. One field over space, so that every layer at a place moves alike."""
import json, re, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from mathutils.interpolate import poly_3d_calc

clamp = lambda x: max(0.0, min(1.0, x))
smooth = lambda x: clamp(x) ** 2 * (3 - 2 * clamp(x))

def heights(rows):
    """The leg's edge of the underwear from its corners [from the middle, height in front, height behind]: places from the middle outwards, a millimetre apart, and both heights there, the corners rounded over 4 cm so that none shows as a crease."""
    x, *lines = np.array(rows, float).T; wide = np.hanning(43)[1:-1]; at = np.arange(-20, round(x[-1] * 1000) + 21) / 1000
    return [at[20:-20], *(np.convolve(np.interp(abs(at), x, line), wide / wide.sum(), "valid") for line in lines)]

def field(S, bones, U):
    """S: parts.json. bones: name -> (parent, place). U: the figure's size beside the one that the lengths below were found on.
    Gives own(piece) -> the weights at a place, for the pieces that need no entry in "moves"; trunk, the same for what bends with the trunk; skin(piece, body) -> the weights of each of its points."""
    groin = S.get("groin"); lines = heights(groin["edge"]) if isinstance(groin, dict) and {"edge", "over"} <= groin.keys() else None
    if lines is None and groin not in (None, "soft"): sys.exit('WEIGHTS "groin" in parts.json is "soft", {"edge": ..., "over": ...} or left out')
    if "bare_shoulder" in S and not {"leftShoulder", "rightShoulder"} <= bones.keys(): sys.exit('WEIGHTS "bare_shoulder" in parts.json gives skin to the shoulder bones, and there are none')
    if "before_ribs" in S and not (len(S["before_ribs"]) == 3 and S["before_ribs"][0] < S["before_ribs"][1] and S["before_ribs"][2] > 0): sys.exit('WEIGHTS "before_ribs" in parts.json is [from how far before the arm\'s joint, from where on wholly (more than the first), over what height under it (more than 0)]')
    neck_low, neck_high = bones["neck"][1].z, bones["head"][1].z
    def neck_weight(p):
        t = (p.z - neck_low) / (neck_high - neck_low)
        low, high = smooth(t / .75), smooth((t - .25) / .75)   # chest to neck, neck to head. They overlap: where one ends as the other begins, the share stands still between two steep places, and a head turned far has a ring round its neck's foot
        return {"chest": 1 - low, "neck": low - high, "head": high}
    # Each step passes from one bone to the next over a stretch round the joint.
    def trunk_weight(p):   # "trunk": "even" in parts.json spreads the bend over the whole belly: for a stout body, and under anything stiff
        step = lambda joint, half: smooth((p.z - bones[joint][1].z + half) / (2 * half))
        if S.get("trunk") == "even": low, high = bones["spine"][1].z - .08 * U, bones["chest"][1].z + .08 * U; t = smooth((p.z - low) / (high - low)); return {"hips": (1 - t) ** 2, "spine": 2 * t * (1 - t), "chest": t * t}
        chest, spine = step("chest", .05 * U), step("spine", .04 * U); return {"chest": chest, "spine": (1 - chest) * spine, "hips": (1 - chest) * (1 - spine)}
    def body_weight(p):
        side = "left" if p.x > 0 else "right"; B = lambda n: bones[n][1]; at = lambda n: B(side + n); x, z = abs(p.x), p.z; step = lambda v, joint, half: smooth((v - joint + half) / (2 * half))
        w = {}; half, below, rise = S.get("armpit", (.035, .11, .05))   # over what width the trunk passes into the arm, sideways and upwards: wide enough, or a raised arm turns the fold in front of it inside out
        half += (S.get("armpit_under", half) - half) * smooth((at("UpperArm").z - z) / (.03 * U))   # below the joint it may be narrower: a wide passage bites a hollow into the inner side of a lowered arm
        def give(b, s):
            if s > 0: w[b] = w.get(b, 0) + s
        arm_ = step(x, abs(at("UpperArm").x), half * U) * max(smooth((z - at("UpperArm").z + below * U) / (rise * U)), smooth((x - abs(at("UpperArm").x) - .03 * U) / (.04 * U)) * smooth((z - at("UpperArm").z + (below + .09) * U) / (rise * U)))   # the second: the underside of a thick sleeve, but not hips or a hem that reach out under the arm
        lifted = 0
        if "bare_shoulder" in S:   # in place of both. line: half width at the joint, half width from .03 under it on, how far the line leans outwards for each metre down, how far outside the joint it begins. slope: the skin that goes with the shoulder bone, from x (none) to x (all that the arm leaves), and how far under the joint it has faded. The passage ends .16 under the joint, below the bust and above a wide waist or a flared hem
            (wide, under, lean, out), (near, far, fade) = S["bare_shoulder"]["line"], S["bare_shoulder"]["slope"]; J = at("UpperArm"); deep = max(0, J.z - z)
            arm_ = step(x, abs(J.x) + out * U + lean * deep, (wide + (under - wide) * smooth(deep / (.03 * U))) * U) * smooth((.16 * U - deep) / (.05 * U)); lifted = smooth((x - near * U) / ((far - near) * U)) * smooth((z - J.z + fade * U) / (fade * U))
        low, hand = step(x, abs(at("LowerArm").x), .035 * U), step(x, abs(at("Hand").x), .012 * U)
        give(side + "UpperArm", arm_ * (1 - low)); give(side + "LowerArm", arm_ * low * (1 - hand)); give(side + "Hand", arm_ * low * hand)
        if "elbow" in S:   # the skin over the elbow's point goes with the joint that turns half as far. Over what half length along the arm, and how far behind the joint it goes wholly with it
            (long, deep), J = S["elbow"], at("LowerArm"); tip = (1 - smooth(abs(x - abs(J.x)) / (long * U))) * smooth((p.y - J.y) / (deep * U))
            for b in ("UpperArm", "LowerArm"): w[side + b] = w.get(side + b, 0) * (1 - tip)
            give(side + "LowerArmBend", arm_ * (1 - hand) * tip)
        give(side + "Shoulder", (1 - arm_) * lifted); rest = (1 - arm_) * (1 - lifted)
        if "before_ribs" in S:   # what stands out there stays with the chest. From how far before the arm's joint the shares of arm and shoulder run out, from where on nothing is left of them, and over what height under the joint this sets in. From .02 outwards of the joint on they come back, and from .07 on the arm is as without it
            (near, far, fade), J = S["before_ribs"], at("UpperArm"); stay = 1 - smooth((J.y - p.y - near * U) / ((far - near) * U)) * smooth((J.z - z) / (fade * U)) * (1 - smooth((x - abs(J.x) - .02 * U) / (.05 * U))); w = {b: s * stay for b, s in w.items()}; rest += (1 - rest) * (1 - stay)
        for b, s in trunk_weight(p).items(): give(b, rest * s)
        return w
    def leg_weight(p):
        side = "left" if p.x >= 0 else "right"; at = lambda n: bones[side + n][1].z; low, foot = 1 - smooth((p.z - at("LowerLeg") + .04 * U) / (.08 * U)), 1 - smooth((p.z - at("Foot") + .02 * U) / (.05 * U))
        return {side + "UpperLeg": 1 - low, side + "LowerLeg": low * (1 - foot), side + "Foot": low * foot}
    def whole_weight(p):   # trunk, arms and legs in one skin: the hips pass into the thighs round the hip joint
        hip, crotch = bones["leftUpperLeg"][1], S.get("crotch", .03)
        if groin == "soft": front = smooth((hip.y - p.y) / (.07 * U)) * (1 - smooth((abs(p.x) - hip.x) / (.08 * U))); s = smooth((hip.z + (.10 - .06 * front) * U - p.z) / ((.30 - .16 * front) * U))   # shorter in front of the thigh only: a line stays before its outer side when the hip bends, none at the hip when the leg goes sideways
        elif lines:   # along the leg's edge of the underwear, so that the edge moves as one line and the crotch stays with the hips
            front, side = smooth((hip.y - p.y) / (.07 * U) + .5), smooth((abs(p.x) - .07 * U) / (.06 * U)); ahead, behind = (np.interp(abs(p.x), lines[0], v) for v in lines[1:])
            above, below = ((side * s + (1 - side) * (front * f + (1 - front) * b)) * U for f, b, s in zip(*groin["over"])); high = p.z - front * ahead - (1 - front) * behind
            s = smooth((above - high) / (above + below)); crotch *= 1 - .75 * smooth(-high / (.03 * U))   # below the edge the thighs part, and neither goes with the other leg
        else:   # in front the passage lies along the groin, from the crotch up to the outside of the hip, short enough for the belly to hide the fold
            front = smooth((hip.y - p.y + .01 * U) / (.06 * U)); out = clamp((abs(p.x) - .02 * U) / (.11 * U))
            s = (1 - front) * smooth((hip.z + .10 * U - p.z) / (.30 * U)) + front * smooth((hip.z + (.13 * out - .01) * U - p.z) / ((.12 + .04 * out) * U))
        w = {b: v * (1 - s) for b, v in body_weight(p).items()}; l = smooth(p.x / (crotch * U) + .5)   # "crotch": over what width the left leg passes into the right
        for q, k in ((Vector((abs(p.x), p.y, p.z)), l), (Vector((-abs(p.x) - 1e-6, p.y, p.z)), 1 - l)):
            for b, v in leg_weight(q).items(): w[b] = w.get(b, 0) + v * k * s
        return w
    def skin(o, body):   # goes with the skin nearest to it, evened out where that jumps from trunk to arm
        near_, names = tree([body])[0], list(bones); W = np.zeros((len(o.data.vertices), len(names))); E = np.array([e.vertices[:] for e in o.data.edges])
        for v in o.data.vertices:
            for b, w in whole_weight(near_.find_nearest(v.co)[0]).items(): W[v.index, names.index(b)] = w
        many = np.bincount(E.ravel(), minlength=len(W))[:, None]
        for _ in range(4):
            near = np.zeros_like(W); np.add.at(near, E[:, 0], W[E[:, 1]]); np.add.at(near, E[:, 1], W[E[:, 0]]); W = W / 2 + near / many / 2
        return [{b: w for b, w in zip(names, row) if w > 0} for row in W.tolist()]
    def digit_weight(names):
        line = [bones[n][1] for n in names]; ahead = (line[-1] - line[-2]).normalized()
        def f(p):
            w, left = {}, 1.0
            for i in (2, 1, 0):
                d = (line[i + 1] - line[i]).normalized() if i < 2 else ahead; s = smooth((p - line[i]).dot(d) / .012 + .5); w[names[i]] = left * s; left *= 1 - s
            w[bones[names[0]][0]] = left; return w
        return f
    def own(name):
        if finger := re.match("Finger_([LR])_([A-Z][a-z]+)", name):
            side, digit = {"L": "left", "R": "right"}[finger[1]], finger[2]; return digit_weight([side + digit + k for k in (("Metacarpal", "Proximal", "Distal") if digit == "Thumb" else ("Proximal", "Intermediate", "Distal"))])
        return whole_weight if name == "Body" else neck_weight if name == "Neck" else body_weight if name.startswith("Hand_") else lambda p: {"head": 1.0}
    return own, trunk_weight, skin

ROLLS = {"UpperArm": ("LowerArm", .2), "LowerArm": ("Hand", .12)}   # bone -> the next one, whose roll it takes up along its length, and from what share of that length on
SHARES = (.4, .8)   # of that roll, one joint each: two keep the limb fuller half-way than one
def rolls(bones, elbow=False):
    """The joints that turn with a part of the next bone's roll, so that the skin of an arm is not wrung at one place: name -> (the bone it hangs from, its place, the bone it follows, its share, whether of the roll alone). elbow: also one in each elbow that takes half of all that the forearm turns, bend and roll, and so keeps its point."""
    out = {}
    for side in ("left", "right"):
        if elbow: out[side + "LowerArmBend"] = (side + "UpperArm", bones[side + "LowerArm"][1].copy(), side + "LowerArm", .5, False)
        for bone, (end, _) in ROLLS.items():
            if side + bone not in bones or side + end not in bones: continue
            a, b = bones[side + bone][1], bones[side + end][1]
            if abs((b - a).normalized().x) < .996: print("WEIGHTS", side + bone, "does not lie along x, about which the joints for its roll would turn: it gets none"); continue   # 5 degrees, chosen
            out.update({f"{side}{bone}Twist{i + 1}": (side + bone, a.lerp(b, (i + 1) / 3), side + end, share, True) for i, share in enumerate(SHARES)})
    return out
def along(bone, p, bones):
    """What share of the roll the skin takes at a place beside the bone."""
    side, kind = ("left", bone[4:]) if bone.startswith("left") else ("right", bone[5:]); end, first = ROLLS[kind]; a, b = bones[bone][1], bones[side + end][1]
    return clamp(((p - a).dot(b - a) / (b - a).length_squared - first) / (1 - first)) * SHARES[-1]
def rolled(bone, p, bones):
    """The one joint that a stiff thing beside the bone goes with: the bone itself or the one of those that roll whose share is nearest to the skin's at that place."""
    if f"{bone}Twist1" not in bones: return bone
    t = along(bone, p, bones); near = min((0, *SHARES), key=lambda s: abs(s - t)); return f"{bone}Twist{SHARES.index(near) + 1}" if near else bone
def spread(row, p, bones):
    """The weights at a place with the arm's own passed on to the joints that roll. Only those of the bone they hang from: where a program does not turn them, everything stands as without them."""
    out = dict(row)
    for bone in [b for b in row if f"{b}Twist1" in bones]:
        w, t, steps = out.pop(bone), along(bone, p, bones), (0, *SHARES)
        for i, (a, b) in enumerate(zip(steps, steps[1:])):
            if a <= t <= b: f = (t - a) / (b - a); names = [bone if s == 0 else f"{bone}Twist{SHARES.index(s) + 1}" for s in (a, b)]; out.update({n: out.get(n, 0) + x for n, x in zip(names, (w * (1 - f), w * f)) if x > 0}); break
    return out

def stiff(pieces, bones, U):
    """pieces: name -> (its bone, its points). Gives the one joint that each goes with. Pieces on one bone that touch are one thing, a ring and its buckle, and go together."""
    near, things = .002 * U, []   # 2 mm between their boxes, chosen: a buckle may float over its strap by that much
    for name, (bone, P) in pieces.items():
        low, high, names = [min(p[k] for p in P) for k in range(3)], [max(p[k] for p in P) for k in range(3)], [name]
        while touch := [t for t in things if t[0] == bone and all(t[1][k] <= high[k] + near and low[k] <= t[2][k] + near for k in range(3))]:   # a larger box may touch what the smaller did not
            for t in touch: things.remove(t); low, high, names = [*map(min, low, t[1])], [*map(max, high, t[2])], names + t[3]
        things.append((bone, low, high, names))
    return {n: rolled(bone, (Vector(low) + Vector(high)) / 2, bones) for bone, low, high, names in things for n in names}
def four(o, turning):
    """turning: what rolls gives. A file keeps four bones at a point, the heaviest; the rest goes here, before the release is measured. Where the joints that roll make them more, they give way, so that the bones they hang from keep what they had."""
    home = lambda b: turning[b][0] if b in turning else b; name = [g.name for g in o.vertex_groups]
    for v in o.data.vertices:
        row = {name[g.group]: g.weight for g in v.groups}
        if len(row) <= 4: continue
        if not turning.keys() & row.keys():
            for b in sorted(row, key=row.get)[:-4]: o.vertex_groups[b].remove([v.index])   # the export makes what stays one again, and so does Blender when it bends
            continue
        whole = {}
        for b, w in row.items(): whole[home(b)] = whole.get(home(b), 0) + w
        most = sorted(whole, key=whole.get, reverse=True)[:4]; new = {b: w for b, w in row.items() if home(b) in most}
        while len(new) > 4:
            least = min((b for b in new if sum(home(b) == home(c) for c in new) > 1), key=new.get); w = new.pop(least)
            to = max((c for c in new if home(c) == home(least)), key=new.get); new[to] += w
        for b in row.keys() - new.keys(): o.vertex_groups[b].remove([v.index])
        for b, w in new.items(): o.vertex_groups[b].add([v.index], w, "REPLACE")

def told(file, name, P, bones):
    """The weights that the piece's own script wrote: piece -> [[x, y, z], {joint: share}] for each place, in Blender's axes. A file splits points along edges, so they are found again by place."""
    rows = json.load(open(file)).get(name) or sys.exit(f"WEIGHTS {file} says nothing of {name}"); near = KDTree(len(rows)); [near.insert(p, i) for i, (p, _) in enumerate(rows)]; near.balance(); out = []
    if lacking := {b for _, row in rows for b in row} - bones.keys(): sys.exit(f"WEIGHTS {name}: {file} names joints that are not there: {', '.join(sorted(lacking))}")
    if any(min(row.values(), default=0) < 0 or abs(sum(row.values()) - 1) > .001 for _, row in rows): sys.exit(f"WEIGHTS {name}: {file} has shares below 0, or shares of a point that do not make 1")
    for p in P:
        _, i, far = near.find(p)
        if far > 1e-4: sys.exit(f"WEIGHTS {name}: {file} has no place within .1 mm of {p[:]}: was it written by another build?")
        out.append(dict(rows[i][1]))
    return out
def mix(swinging, base):
    """What hangs: its share None goes to what it hangs from, spread as base says."""
    w = {b: x for b, x in swinging.items() if b is not None}
    for b, x in base.items(): w[b] = w.get(b, 0) + x * swinging.get(None, 0)
    return w
def tree(pieces):
    """The surface of some pieces, and for each of its faces the piece and the points it has there."""
    P, F, of = [], [], []
    for o in pieces: n = len(P); P += [v.co[:] for v in o.data.vertices]; F += [[i + n for i in p.vertices] for p in o.data.polygons]; of += [(o, p.vertices[:]) for p in o.data.polygons]
    return BVHTree.FromPolygons(P, F), of
def like(o, pieces, have):
    """The weights of the nearest place on those pieces. have: piece -> the weights of each of its points."""
    near, of = tree(pieces); out = []
    for v in o.data.vertices:
        at, _, i, _ = near.find_nearest(v.co); q, corners = of[i]; w = {}
        for c, s in zip(corners, poly_3d_calc([q.data.vertices[c].co for c in corners], at)):
            for b, x in have[q.name][c].items(): w[b] = w.get(b, 0) + s * x
        out.append(w)
    return out
