"""How much each bone moves each point. One field over space, so that every layer at a place moves alike."""
import json, math, re, sys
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

FAN = {"bare_shoulder": {"line": [.062, .05, .5, .002], "slope": [.03, .115, .1]}}   # below the cap and at the armpit the fan keeps to this passage
def fans(S, bones):
    """Does parts.json ask for "shoulder": "fan", and can it be had?"""
    if S.get("shoulder") not in (None, "fan"): sys.exit('WEIGHTS "shoulder" in parts.json is "fan" or left out')
    bust = S.get("bust")
    if bust is not None and not S.get("shoulder"): sys.exit('WEIGHTS "bust" in parts.json needs "shoulder": "fan"')
    if not S.get("shoulder"): return False
    if bust is not None and not (isinstance(bust, list) and [type(h) in (int, float) for h in bust] == [True, True] and bones["leftUpperArm"][1].z > bust[0] > bust[1] > bones["spine"][1].z): sys.exit('WEIGHTS "bust" in parts.json is [height of its upper edge, height of the fold under it], both between the arm\'s joint and the spine\'s')
    if twice := [k for k in ("bare_shoulder", "armpit", "armpit_under", "elbow") if k in S]: sys.exit(f'WEIGHTS "shoulder": "fan" in parts.json settles shoulder, armpit and elbow by itself: take out {", ".join(twice)}')
    a, b = bones["neck"][1], bones["head"][1]
    if 2 * (b.z - a.z) <= (b - a).length: sys.exit('WEIGHTS "shoulder": "fan" in parts.json measures the neck upwards: the head joint has to lie above the neck joint, with the line between them no more than 60 degrees off upright')
    for side in ("left", "right"):
        if not {side + "LowerArm", side + "Hand"} <= bones.keys() or bones[side + "UpperArm"][0] != side + "Shoulder": sys.exit(f'WEIGHTS "shoulder": "fan" in parts.json needs {side}LowerArm, {side}Hand and a {side}Shoulder that carries the arm')
        for bone, end in (("UpperArm", "LowerArm"), ("LowerArm", "Hand")):
            if abs((bones[side + end][1] - bones[side + bone][1]).normalized().x) < .996: sys.exit(f'WEIGHTS "shoulder": "fan" in parts.json needs arms along x in the rest pose, and {side}{bone} lies more than 5 degrees off it')
    return True
def rim(ring, bones, U):
    """Where the neck's skin meets the stiff head: a place in its middle, its height there as a function of the place, how far it reaches from the middle. ring: its points in order, from out/neck-ring.json; without them, half-way between both joints and square to the line through them."""
    if ring is None: a, b = bones["neck"][1], bones["head"][1]; mid = a.lerp(b, .53); return mid, lambda p: mid.z - ((p.x - mid.x) * (b.x - a.x) + (p.y - mid.y) * (b.y - a.y)) / (b.z - a.z), .035 * U
    P = np.array(ring, float); mid = P.mean(0); d = P - mid; turn = np.unwrap(np.arctan2(d[:, 1], d[:, 0])); steps = np.diff([*turn, turn[0] + 2 * np.pi * np.sign(turn[-1] - turn[0])])
    if not (all(steps > 0) or all(steps < 0)): sys.exit("WEIGHTS out/neck-ring.json: its points have to go round the neck once, without a step back, for \"shoulder\": \"fan\"")
    tilt = np.linalg.lstsq(d[:, :2], d[:, 2], rcond=None)[0]; off = d[:, 2] - d[:, :2] @ tilt   # a plane, and in each direction what the ring lies above or below it: so each of its points is on the edge, whatever its shape
    def edge(p):
        x, y = p.x - mid[0], p.y - mid[1]; at = lambda v: np.interp(math.atan2(y, x), turn, v, period=2 * np.pi)
        return mid[2] + x * tilt[0] + y * tilt[1] + at(off) * min(1, math.hypot(x, y) / at(np.hypot(*d.T[:2])))   # less towards the middle, where all directions meet
    return Vector(mid), edge, float(np.hypot(*d.T[:2]).max())

def rises(S, bones, U):
    """With "bust" in parts.json, how far a place goes up with the joint of the breast on its side. It goes whole, the fold with it: what is drawn long lies above it, and below the fold on the ribs. Not between the two sides and on the flank."""
    if not S.get("bust"): return None
    (top, fold), back = S["bust"], bones["leftUpperArm"][1].y; edge = max(top, (top + fold) / 2 + .035 * U)   # the lower half is whole, however low the bust is
    return lambda p: smooth((edge - p.z) / (.07 * U) + .5) * smooth((p.z - fold) / (.12 * U) + 1) * smooth((abs(p.x) - .005 * U) / (.05 * U)) * smooth((back - p.y + .05 * U) / (.13 * U))

def field(S, bones, U, ring=None, pressed=None):
    """S: parts.json. bones: name -> (parent, place). U: the figure's size beside the one that the lengths below were found on. ring: the points of the head's edge at the neck, for "shoulder": "fan". pressed: what press.Press gives.
    Gives own(piece) -> the weights at a place, for the pieces that need no entry in "moves"; trunk, the same for what bends with the trunk; skin(piece, body) -> the weights of each of its points."""
    groin = S.get("groin"); lines = heights(groin["edge"]) if isinstance(groin, dict) and {"edge", "over"} <= groin.keys() else None
    if lines is None and groin not in (None, "soft"): sys.exit('WEIGHTS "groin" in parts.json is "soft", {"edge": ..., "over": ...} or left out')
    if "bare_shoulder" in S and not {"leftShoulder", "rightShoulder"} <= bones.keys(): sys.exit('WEIGHTS "bare_shoulder" in parts.json gives skin to the shoulder bones, and there are none')
    if "before_ribs" in S and not (len(S["before_ribs"]) == 3 and S["before_ribs"][0] < S["before_ribs"][1] and S["before_ribs"][2] > 0): sys.exit('WEIGHTS "before_ribs" in parts.json is [from how far before the arm\'s joint, from where on wholly (more than the first), over what height under it (more than 0)]')
    if fanned := fans(S, bones): S = {**S, **FAN}; collar, edge, reach = rim(ring, bones, U)
    breast = rises(S, bones, U)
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
        if fanned:   # that passage knows the shoulder only. From .3 to .7 of the way to the elbow all becomes the arm's, down to .2 under the line through its joints, so that neither a thick arm nor a low or short one leaves skin with the trunk
            J, E, H = at("UpperArm"), at("LowerArm"), at("Hand"); under = np.interp(x, [abs(j.x) for j in (J, E, H)], [j.z for j in (J, E, H)]) - z; arm_ += (1 - arm_) * smooth(((x - abs(J.x)) / abs(E.x - J.x) - .3) / .4) * smooth((.25 * U - under) / (.05 * U))
        low, hand = step(x, abs(at("LowerArm").x), .197 * abs(at("LowerArm").x - at("UpperArm").x) if fanned else .035 * U), step(x, abs(at("Hand").x), .012 * U)
        give(side + "UpperArm", arm_ * (1 - low)); give(side + "LowerArm", arm_ * low * (1 - hand)); give(side + "Hand", arm_ * low * hand)
        if "elbow" in S:   # the skin over the elbow's point goes with the joint that turns half as far. Over what half length along the arm, and how far behind the joint it goes wholly with it
            (long, deep), J = S["elbow"], at("LowerArm"); tip = (1 - smooth(abs(x - abs(J.x)) / (long * U))) * smooth((p.y - J.y) / (deep * U))
            for b in ("UpperArm", "LowerArm"): w[side + b] = w.get(side + b, 0) * (1 - tip)
            give(side + "LowerArmBend", arm_ * (1 - hand) * tip)
        if fanned: half = min(low, 1 - low); w = {side + "UpperArm": arm_ * (1 - low - half), side + "LowerArm": arm_ * (low - half) * (1 - hand), side + "LowerArmBend": arm_ * 2 * half * (1 - hand), side + "Hand": arm_ * (low + half) * hand}   # over .4 of the upper arm's length, and in the middle with the joint that turns half as far: no point is averaged over the whole angle
        give(side + "Shoulder", (1 - arm_) * lifted); rest = (1 - arm_) * (1 - lifted)
        stay = 1
        if "before_ribs" in S:   # what stands out there stays with the chest. From how far before the arm's joint the shares of arm and shoulder run out, from where on nothing is left of them, and over what height under the joint this sets in. From .02 outwards of the joint on they come back, and from .07 on the arm is as without it
            (near, far, fade), J = S["before_ribs"], at("UpperArm"); stay = 1 - smooth((J.y - p.y - near * U) / ((far - near) * U)) * smooth((J.z - z) / (fade * U)) * (1 - smooth((x - abs(J.x) - .02 * U) / (.05 * U)))
            if not fanned: w = {b: s * stay for b, s in w.items()}; rest += (1 - rest) * (1 - stay)
        for b, s in trunk_weight(p).items(): give(b, rest * s)
        if not fanned: return w
        w = {b: s * stay for b, s in on_fan(p, w, side, at("UpperArm"), at("LowerArm")).items()}
        for b, s in trunk_weight(p).items(): give(b, (1 - stay) * s)   # what "before_ribs" takes, it takes from the fan
        risen = 0
        if breast:
            risen = breast(p) * (1 - arm_)
            w = {**{b: s * (1 - risen) for b, s in w.items()}, side + "Bust": risen}
        return on_neck(p, w, risen)
    def on_fan(p, w, side, J, E):   # how far a place goes with the arm, 0 to 1, lies between the two of trunk, quarter, half, three quarters and arm that stand next to it: none is averaged over more than a quarter of the swing. The cap's share must not lag far behind the underside's, or a raised arm is pinched there; if it ends much sooner than half-way to the elbow, a lowered one gets a corner
        out, along = abs(p.x) / abs(J.x), (abs(p.x) - abs(J.x)) / abs(E.x - J.x)   # shares of the way to the joint, and from there to the elbow
        if along > .79: return w
        cap = smooth((p.z - J.z + .0447 * U) / (.0776 * U)) * smooth((out - .362) / .471); arm = w.pop(side + "UpperArm", 0); arm += (smooth(.45 * (out - .362) / .638 if out < 1 else .45 + .55 * along / .5) - arm) * cap
        k = min(3, int(arm * 4)); part, whole, low = arm * 4 - k, sum(w.values()), min(1, arm / .75); new = {}
        if not whole: w, whole = {side + "Shoulder": 1}, 1   # where the passage leaves nothing to the trunk and the fan does
        def more(b, s): new[b] = new.get(b, 0) + s
        def roll(s):
            at = min(4, max(0, (along - ROLLED[0]) / (ROLLED[1] - ROLLED[0])))
            for i, b in enumerate(("ArmRoot", "ArmRollA", "ArmRollB", "ArmRollC", "UpperArm")): more(side + b, s * max(0, 1 - abs(at - i)))
        if k < 3:   # A and B sink with the slope, so below the cap, over the breast and at the armpit, only C has a share
            more(side + ("Slope", "ShoulderA", "ShoulderB")[k], cap * (1 - part)); more(side + "Shoulder" + "ABC"[k], cap * part); more(side + "ShoulderC", (1 - cap) * low)
            for b, s in w.items(): more(b, s / whole * (1 - cap) * (1 - low))
        else:   # the arm's own roll begins below the cap, a quarter from joint to joint: over the whole of it the arm would be wrung
            more(side + "ShoulderC", 1 - part); roll(part)
        if past := smooth((along - .535) / .255):   # where the fan ends the arm's own part is with the arm alone, and what hangs far below it with the trunk as beyond
            new = {b: s * (1 - past) for b, s in new.items()}; roll(arm * past)
            for b, s in w.items(): more(b, s / whole * (1 - arm) * past)
        return {b: s for b, s in new.items() if s > 0}
    def on_neck(p, w, risen):   # the head is stiff, so at its edge the neck is wholly with it
        long = neck_high - neck_low; h = (p.z - edge(p)) / long; near = 1 - smooth(math.hypot(p.x - collar.x, p.y - collar.y) / (1.18 * reach) - 1)
        if ring is None: near += (1 - near) * smooth(h / .35 + 1) * (1 - smooth((abs(p.x / bones["leftUpperArm"][1].x) - .6) / .24))   # how broad the neck is nobody has said: from the edge up all is the head's, out to where the shoulder begins
        low = smooth((h + 1.04) / .714) * near; high = min(low, smooth((h + .65) / .65) * near)
        w = {**{b: s * (1 - low) for b, s in w.items()}, "neck": low - high, "head": high}; least = sorted([0] * 5 + [*w.values()])[-5] * min(1, 20 * max(low, risen)); whole = sum(max(0, s - least) for s in w.values())   # a file keeps four shares: the fifth runs out into nothing together with the fourth, or the skin would step where they change places
        return {b: (s - least) / whole for b, s in w.items() if s > least}
    def leg_weight(p):
        side = "left" if p.x >= 0 else "right"; at = lambda n: bones[side + n][1].z; low, foot = 1 - smooth((p.z - at("LowerLeg") + .04 * U) / (.08 * U)), 1 - smooth((p.z - at("Foot") + .02 * U) / (.05 * U))
        toes = 0
        if fanned and side + "Toes" in bones: toe = bones[side + "Toes"][1]; way = (toe - bones[side + "Foot"][1]).xy; toes = smooth((p - toe).xy.dot(way.normalized()) / (.0292 * U) + .5) if way.length > .01 * U else 0   # an upright crease, square to the foot as seen from above; a foot that points straight down has none
        return {side + "UpperLeg": 1 - low, side + "LowerLeg": low * (1 - foot), side + "Foot": low * foot * (1 - toes), **({side + "Toes": low * foot * toes} if toes else {})}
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
        return pressed.give(w, p) if pressed else w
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
        return whole_weight if name == "Body" or fanned and name == "Neck" else neck_weight if name == "Neck" else body_weight if name.startswith("Hand_") else lambda p: {"head": 1.0}
    return own, trunk_weight, skin

ROLLED = (.0877, .263, .4386, .614, .79)   # with "shoulder": "fan", where on the way from shoulder to elbow the skin has taken up none, a quarter, a half, three quarters and all of the upper arm's roll
def fan(S, bones, U):
    """The joints of "shoulder": "fan" in parts.json: name -> (what it hangs from, its place, its constraint or None), as moves.own_joints gives them. ShoulderA, B and C turn by a quarter, a half and three quarters of the arm's swing, ArmRoot by all of it but not by the roll, ArmRollA, B and C by quarters of that too; Slope, the collarbone's end, sinks with a lowered arm.
    All but Slope and ShoulderA hang from the upper arm, so that the arm's skin goes with it where a program does not know the constraints; those two stay with the shoulder bone there, and the skin passes over at the joint. So the others have to be turned back first: SteadyA, B and C each point an axis at a mark on the shoulder bone, the third then stands as that bone does. The first looks ahead and 30 degrees down: pointed outwards at once, an arm straight up by way of the front, which has rolled by half a turn, would have two ways back."""
    out = {}
    if not fans(S, bones): return out
    for side, way in (("left", 1), ("right", -1)):
        J, E = bones[side + "UpperArm"][1], bones[side + "LowerArm"][1]; long, far, slope = abs(E.x - J.x), 1.83 * U, (-.638 * abs(J.x), .0356 * U)
        def put(name, above, x=0, up=0, back=0, **then):
            out[side + name] = side + above, (J.x + way * x, J.y + back, J.z + up), next(((kind, side + whom, {"rollAxis": "X", "weight": share} if kind == "roll" else {"aimAxis": axis, "weight": share}) for kind, (whom, axis, share) in then.items()), None)
        X = "PositiveX" if way > 0 else "NegativeX"
        put("ArmMark", "UpperArm", far); put("SlopeMark", "UpperArm", .042 * U, slope[1]); put("SteadyMarkA", "Shoulder", up=-far / 2, back=-far * .866); put("SteadyMarkB", "Shoulder", far); put("SteadyMarkC", "Shoulder", up=far)
        put("SteadyA", "UpperArm", aim=("SteadyMarkA", X, 1)); put("SteadyB", "SteadyA", aim=("SteadyMarkB", X, 1)); put("SteadyC", "SteadyB", aim=("SteadyMarkC", "PositiveY", 1))
        put("Slope", "Shoulder", *slope, aim=("SlopeMark", X, .3)); put("SlopeArm", "SteadyC", *slope, aim=("SlopeMark", X, .3))
        for name, above, share in (("ShoulderA", "Slope", .25), ("ShoulderB", "SlopeArm", .5), ("ShoulderC", "SteadyC", .75)): put(name, above, -.0091 * U, .0091 * U, aim=("ArmMark", X, share))
        put("ArmRoot", "SteadyC", aim=("ArmMark", X, 1))
        if bust := S.get("bust"): out[side + "Bust"] = "chest", (-way * .2 * U, J.y, sum(bust) / 2), ("roll", side + "Shoulder", {"rollAxis": "Z", "weight": .17})   # a small turn about a place beyond the middle lifts it nearly straight; with the shoulder bone itself it would swing outwards
        for name, at, share in zip("ABC", ROLLED[1:], (.25, .5, .75)): put("ArmRoll" + name, "ArmRoot", at * long, roll=("UpperArm", "X", share))
    return out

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
