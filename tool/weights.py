"""How much each bone moves each point. One field over space, so that every layer at a place moves alike."""
import re
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

clamp = lambda x: max(0.0, min(1.0, x))
smooth = lambda x: clamp(x) ** 2 * (3 - 2 * clamp(x))

def field(S, bones, U, chains_of_skirt=None):
    """S: parts.json. bones: name -> (parent, place). U: the figure's size beside the one that the lengths below were found on. Gives by_name(piece) -> weights of a point, and worn_weight."""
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
        def give(b, s):
            if s > 0: w[b] = w.get(b, 0) + s
        arm_ = step(x, abs(at("UpperArm").x), half * U) * max(smooth((z - at("UpperArm").z + below * U) / (rise * U)), smooth((x - abs(at("UpperArm").x) - .03 * U) / (.04 * U)) * smooth((z - at("UpperArm").z + (below + .09) * U) / (rise * U)))   # the second: the underside of a thick sleeve, but not hips or a hem that reach out under the arm
        low, hand = step(x, abs(at("LowerArm").x), .035 * U), step(x, abs(at("Hand").x), .012 * U)
        give(side + "UpperArm", arm_ * (1 - low)); give(side + "LowerArm", arm_ * low * (1 - hand)); give(side + "Hand", arm_ * low * hand); rest = 1 - arm_
        for b, s in trunk_weight(p).items(): give(b, rest * s)
        return w
    def leg_weight(p):
        side = "left" if p.x > 0 else "right"; at = lambda n: bones[side + n][1].z; low, foot = 1 - smooth((p.z - at("LowerLeg") + .04 * U) / (.08 * U)), 1 - smooth((p.z - at("Foot") + .02 * U) / (.05 * U))
        return {side + "UpperLeg": 1 - low, side + "LowerLeg": low * (1 - foot), side + "Foot": low * foot}
    def whole_weight(p):   # trunk, arms and legs in one skin: the hips pass into the thighs round the hip joint
        s = smooth((bones["leftUpperLeg"][1].z + .04 * U - p.z) / (.17 * U)); w = {b: v * (1 - s) for b, v in body_weight(p).items()}; l = smooth(p.x / (S.get("crotch", .03) * U) + .5)   # "crotch": over what width the left leg passes into the right
        for q, k in ((Vector((abs(p.x), p.y, p.z)), l), (Vector((-abs(p.x) - 1e-6, p.y, p.z)), 1 - l)):
            for b, v in leg_weight(q).items(): w[b] = w.get(b, 0) + v * k * s
        return w
    def worn_weight(o, body):   # cloth goes with the skin nearest to it, evened out where that jumps from trunk to arm
        skin = BVHTree.FromPolygons([v.co[:] for v in body.data.vertices], [p.vertices[:] for p in body.data.polygons]); names = list(bones); W = np.zeros((len(o.data.vertices), len(names))); E = np.array([e.vertices[:] for e in o.data.edges])
        for v in o.data.vertices:
            for b, w in whole_weight(skin.find_nearest(v.co)[0]).items(): W[v.index, names.index(b)] = w
        many = np.bincount(E.ravel(), minlength=len(W))[:, None]
        for _ in range(4):
            near = np.zeros_like(W); np.add.at(near, E[:, 0], W[E[:, 1]]); np.add.at(near, E[:, 1], W[E[:, 0]]); W = W / 2 + near / many / 2
        return lambda i: {b: w for b, w in zip(names, W[i].tolist()) if w > 0}
    def skirt_weight(p):   # passes from hips to thighs exactly as the skin beneath it does
        give = smooth((bones["leftUpperLeg"][1].z + .04 * U - p.z) / (.17 * U)); left = smooth(p.x / (.12 * U) + .5)
        return {"hips": 1 - give, "leftUpperLeg": give * left, "rightUpperLeg": give * (1 - left)}
    def digit_weight(names):
        line = [bones[n][1] for n in names]; ahead = (line[-1] - line[-2]).normalized()
        def f(p):
            w, left = {}, 1.0
            for i in (2, 1, 0):
                d = (line[i + 1] - line[i]).normalized() if i < 2 else ahead; s = smooth((p - line[i]).dot(d) / .012 + .5); w[names[i]] = left * s; left *= 1 - s
            w[bones[names[0]][0]] = left; return w
        return f
    def by_name(name):
        for pattern, names in S.get("digits", {}).items():
            if re.search(pattern, name): return digit_weight(names)
        for pattern, f in ((S.get("whole"), whole_weight), (S.get("wear"), whole_weight), (S.get("stiff"), trunk_weight), (S.get("skirt", {}).get("parts"), chains_of_skirt or skirt_weight), (S.get("legs"), leg_weight), (S.get("body"), body_weight)):
            if pattern and re.search(pattern, name): return f
    return by_name, worn_weight, neck_weight
