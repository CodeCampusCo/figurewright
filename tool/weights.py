"""How much each bone moves each point. One field over space, so that every layer at a place moves alike."""
import re, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc

clamp = lambda x: max(0.0, min(1.0, x))
smooth = lambda x: clamp(x) ** 2 * (3 - 2 * clamp(x))

def field(S, bones, U):
    """S: parts.json. bones: name -> (parent, place). U: the figure's size beside the one that the lengths below were found on.
    Gives own(piece) -> the weights at a place, for the pieces that need no entry in "moves"; trunk, the same for what bends with the trunk; skin(piece, body) -> the weights of each of its points."""
    if S.get("groin", "soft") != "soft": sys.exit('WEIGHTS "groin" in parts.json is "soft" or left out')
    neck_low, neck_high = bones["neck"][1].z, bones["head"][1].z
    def neck_weight(p):
        t = (p.z - neck_low) / (neck_high - neck_low)
        return {"chest": 1 - smooth(t * 2), "neck": smooth(t * 2) * (1 - smooth(t * 2 - 1)), "head": smooth(t * 2 - 1)}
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
        low, hand = step(x, abs(at("LowerArm").x), .035 * U), step(x, abs(at("Hand").x), .012 * U)
        give(side + "UpperArm", arm_ * (1 - low)); give(side + "LowerArm", arm_ * low * (1 - hand)); give(side + "Hand", arm_ * low * hand); rest = 1 - arm_
        for b, s in trunk_weight(p).items(): give(b, rest * s)
        return w
    def leg_weight(p):
        side = "left" if p.x >= 0 else "right"; at = lambda n: bones[side + n][1].z; low, foot = 1 - smooth((p.z - at("LowerLeg") + .04 * U) / (.08 * U)), 1 - smooth((p.z - at("Foot") + .02 * U) / (.05 * U))
        return {side + "UpperLeg": 1 - low, side + "LowerLeg": low * (1 - foot), side + "Foot": low * foot}
    def whole_weight(p):   # trunk, arms and legs in one skin: the hips pass into the thighs round the hip joint
        hip = bones["leftUpperLeg"][1]
        if S.get("groin") == "soft": front = smooth((hip.y - p.y) / (.07 * U)) * (1 - smooth((abs(p.x) - hip.x) / (.08 * U))); s = smooth((hip.z + (.10 - .06 * front) * U - p.z) / ((.30 - .16 * front) * U))   # shorter in front of the thigh only: a line stays before its outer side when the hip bends, none at the hip when the leg goes sideways
        else:   # in front the passage lies along the groin, from the crotch up to the outside of the hip, short enough for the belly to hide the fold
            front = smooth((hip.y - p.y + .01 * U) / (.06 * U)); out = clamp((abs(p.x) - .02 * U) / (.11 * U))
            s = (1 - front) * smooth((hip.z + .10 * U - p.z) / (.30 * U)) + front * smooth((hip.z + (.13 * out - .01) * U - p.z) / ((.12 + .04 * out) * U))
        w = {b: v * (1 - s) for b, v in body_weight(p).items()}; l = smooth(p.x / (S.get("crotch", .03) * U) + .5)   # "crotch": over what width the left leg passes into the right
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
