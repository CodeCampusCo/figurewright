""""bust_press" in parts.json: a breast that gives way to an arm pressing on it, and comes out on the side across from the arm. Nothing but what VRM has: springs that the arms push, and joints that follow them by constraints, so a player needs nothing of its own.

A ball on a spring, the breast's middle, is pushed aside by capsules in the arms. An eye close before it aims at it: its turn levels off at a quarter however far the ball goes, so the breast gives way to a certain depth and the arm then sinks in. A second ball tells from which side the arm comes. Four eyes look at it, each from beyond it on a side of its own: the ball coming nearer turns an eye far, going away it hardly turns it. Each of the four turns a joint whose skin then comes out."""
import math, sys
import numpy as np
from mathutils import Matrix, Vector
from mathutils.interpolate import poly_3d_calc
from mathutils.kdtree import KDTree
import weights

NAME = "pressing arms"      # the group of colliders in the file
MOST = .025      # metres of depth: from .03 on the skin gets hollow beside the arm and parts from it in a straight edge
TALL = .165      # from the fold to the upper edge of the bust on which the lengths below were found; they grow and shrink with it
DEPTH = .222     # metres that the skin gives way, for each share of the eye's turn that it takes
LEVER = (-.113, -.113, 0)      # from the ball to what it swings round, inwards and down: it gives way inwards and upwards, forwards and back
SIDES = {"Inner": (-1, 0, 1.9), "Upper": (0, 1, 1.45), "Outer": (1, 0, .55), "Lower": (0, -1, .65)}      # where it lies, and how much more than the middle of them it turns, so that each comes out about as far
ARMS = (("UpperArm", "LowerArm", .25, .6), ("UpperArm", "LowerArm", .6, 1), ("LowerArm", "Hand", 0, .55), ("LowerArm", "Hand", .55, 1), ("Hand", "MiddleProximal", 0, 1))      # capsules: from which joint towards which, from where to where on the way
AXES = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])      # from y up and z forward, as all is reckoned here, to Blender's axes
there = lambda p: Vector(AXES @ p)
unit = lambda v: v / np.linalg.norm(v)
def refuse(what): sys.exit(f'PRESS "bust_press" in parts.json {what}')

def wanted(S):
    """How deep, or None. An outfit that switches the bust off switches this off too."""
    deep = S.get("bust_press")
    if deep is None or "bust" in S and S["bust"] is None: return None
    if not S.get("bust"): refuse('needs "bust"')
    if type(deep) not in (int, float) or not 0 < deep <= MOST: refuse(f"is how deep an arm presses the breast in before it sinks into it, in metres, above 0 and at most {MOST}")
    return deep

class Press:
    """joints: name -> (what it hangs from, its place, its constraint or None), in Blender's axes as weights.fan gives them; turned: how a joint stands in the T-pose, where not along the axes; springs, pushers: as Chains.springs gives them; give(w, p): the shares at a place with the breast's own passed on."""
    def __init__(self, deep, S, bones, U, body, skins):
        """skins: the character's own skin, the arms and hands among it."""
        top, fold = S["bust"]; self.size = k = (top - fold) / TALL; self.bones, self.top = bones, top
        self.skin, self.of = weights.tree([body]); self.at = {"left": self.middle(top, fold, 1), "right": self.middle(top, fold, -1)}; out = min(o for *_, o in self.at.values())
        if deep > (most := math.floor(1e4 * min(.5 * out, .15 * (top - fold), MOST)) / 1e4): refuse(f"cannot be {deep}: this breast stands out by {1000 * out:.0f} mm, and for its size {most} is the most")
        self.joints, self.turned, self.springs, self.pushers = {}, {}, [], {NAME: self.arms(weights.tree(skins)[0])}
        for side, way in (("left", 1), ("right", -1)): self.breast(side, way, deep / k)
        self.free_ = self.loose(weights.field(S, bones, U)[0]("Body"), body)

    def middle(self, top, fold, way):
        """The ball's place on one side, x outwards, and its radius, and how far that breast stands out before the breastbone: at the height of the foremost of it and no further in, and in a broad one close under the skin of its outer side, where most arms come from."""
        ahead = lambda x, z: next((-h[0].y for h in [self.skin.ray_cast(Vector((way * x, -10, z)), Vector((0, 1, 0)))] if h[0]), -10)
        wide = self.bones["leftUpperArm"][1].x; P = np.array([(x, z, y, y - ahead(.001 * self.size, z)) for z in np.linspace(fold, top, 34) for x in np.linspace(.07, 1, 50) * wide for y in [ahead(x, z)]])
        out = P[:, 3].max()
        if out < .1 * (top - fold): refuse('needs a breast that stands out between the two heights of "bust"')
        x, y = P[P[:, 2] > P[:, 2].max() - .1 * out][:, :2].mean(0); mid = np.array([x, y, P[:, 2].max() - .48 * (top - fold)]); thick = .3 * (top - fold)
        if not (side := self.skin.ray_cast(there(mid * [way, 1, 1]), Vector((way, 0, 0))))[0]: refuse("needs skin all round the breast, and finds none on its outer side")
        mid[0] = max(x, abs(side[0].x) - 1.2 * thick); return mid, min(thick, .85 * self.skin.find_nearest(there(mid * [way, 1, 1]))[3]), out

    def arms(self, skin):
        """Capsules as thick as the bare arm is on its thicker sides, a little less, so that it rests against the skin."""
        made = []; rays = [Vector((0, math.sin(a), math.cos(a))) for a in np.linspace(0, 2 * math.pi, 8, False)]
        for side in ("left", "right"):
            for bone, end, a, b in ARMS:
                if side + end not in self.bones: continue      # a hand without fingers
                p, q = self.bones[side + bone][1], self.bones[side + end][1]; a, b = p.lerp(q, a), p.lerp(q, b); far = [h[3] for t in (.1, .3, .5, .7, .9) for d in rays for h in [skin.ray_cast(a.lerp(b, t), d)] if h[0]]
                if not far: refuse(f"needs skin round {side + bone}, and none was found")
                made.append((side + bone, a, b, float(np.quantile(far, .7)) - .003 * self.size))
        return made

    def breast(self, side, way, deep):
        """deep: on the bust that the lengths were found on."""
        k, (mid, reach, _), home = self.size, self.at[side], side + "Bust"; c = mid * [way, 1, 1]; ahead = np.array([0, 0, 1.])
        def put(name, above, at, turn=None, **then):
            self.joints[home + name] = home + above, there(at), next(((kind, home + whom, how) for kind, (whom, how) in then.items()), None)
            if turn is not None: self.turned[home + name] = Matrix((AXES @ turn).tolist())
        def ball(name, swings):
            put(name, "", swings); put(name + "End", name, c)
            self.springs.append((home + name, home, [NAME], [(home + n, {"hitRadius": round(reach, 4), "stiffness": round(6.25 * float(np.linalg.norm(swings - c)), 3), "gravityPower": 0, "gravityDir": [0, -1, 0], "dragForce": .9}) for n in (name, name + "End")]))
        aim = {"aimAxis": "PositiveX", "weight": 1}; root = c + np.array(LEVER) * [way, 1, 1] * k
        x = unit(c - root); y = unit(np.cross(ahead, x)); stands = np.column_stack([x, y, np.cross(x, y)])
        ball("Whole", root); put("Eye", "", c - .019 * k * x, stands, aim=("WholeEnd", aim)); put("Yield", "", root, stands, rotation=("Eye", {"weight": round(deep / DEPTH, 4)}))
        ball("Side", c - .3 * k * ahead)      # along the depth, so that it goes up, down, in or out as the arm pushes
        for name, (sx, sy, more) in SIDES.items():
            r = np.array([sx * way, sy, 0.]); gaze = unit(.002 * ahead - .006 * r); main = np.cross(ahead, r); looks = np.column_stack([gaze, main, np.cross(gaze, main)]); at = c + (.006 * r - .002 * ahead) * k      # turned about main, the gaze goes from across over ahead to its own side
            put(name + "Eye", "", at, looks, aim=("SideEnd", aim)); put(name + "Turn", "", at, looks, roll=(name + "Eye", {"rollAxis": "Y", "weight": 1}))      # without what a ball that passes sideways tilts it
            spots = [self.skin.ray_cast(Vector((s.x, -10, s.z)), Vector((0, 1, 0)))[:2] for a in (.7, .9) for b in (-.2, 0, .2) for s in [there(c + (a * r + b * np.array([-r[1], r[0], 0])) * reach)]]
            skin, out = (AXES.T @ np.mean([s[i] for s in spots], 0) for i in (0, 1)); n = unit(unit(out) + .8 * r)      # not only the way the skin looks, which is mostly ahead, but to its side too
            t = skin - c; t = unit(t - t @ n * n); m = np.cross(t, n)      # the lever lies in the skin, so that it comes out as it turns
            put(name, "Yield", skin - .25 * k * t, np.column_stack([np.cross(m, t), m, t]), rotation=(name + "Turn", {"weight": round(min(1, deep * more), 4)}))

    def loose(self, own, body):
        """For each point of the body how far it gives way, 0 to 1: nothing where the skin hangs on other joints than the breast and the trunk, on the line between the two sides, or far from the breast, and more and more away from there."""
        P = [v.co for v in body.data.vertices]; rows = [own(p) for p in P]; bust = [w.get("leftBust", 0) + w.get("rightBust", 0) for w in rows]; trunk = [b + sum(w.get(n, 0) for n in ("chest", "upperChest", "spine")) for b, w in zip(bust, rows)]
        def near(P):
            t = KDTree(len(P)); [t.insert(p, i) for i, p in enumerate(P)]; t.balance(); return lambda p: t.find(p)[2]
        if not (full := [p for p, b in zip(P, bust) if b > .89]): refuse('finds no skin that goes with the breast: are the two heights of "bust" those of the body?')
        breast = near(full); edge = [P[a].lerp(P[b], P[a].x / (P[a].x - P[b].x)) for e in body.data.edges for a, b in [e.vertices] if P[a].x * P[b].x < 0]
        fixed = near(edge + [p for p, b, t in zip(P, bust, trunk) if b < .89 and (t < .985 or abs(p.x) < .004 * self.size or breast(p) > .04 * self.size)])
        return [weights.smooth(fixed(p) / (.1 * self.size)) * weights.smooth((self.top + .03 * self.size - p.z) / (.1 * self.size)) for p in P]

    def give(self, w, p):
        at, _, i, _ = self.skin.find_nearest(p); o, corners = self.of[i]; free = sum(s * self.free_[c] for c, s in zip(corners, poly_3d_calc([o.data.vertices[c].co for c in corners], at)))
        if free < 1e-6: return w
        side, way = ("left", 1) if p.x > 0 else ("right", -1); mid = self.at[side][0]; x, y = p.x * way - mid[0], p.z - mid[1]; far = math.hypot(x, y); ring = weights.smooth(far / (.06 * self.size))
        new = {name: ring * (max(x * a + y * b, 0) / max(far, 1e-9)) ** 2 + (1 - ring) / 4 for name, (a, b, _) in SIDES.items()}      # by the square of the cosine, so that two neighbours share what lies between; towards the middle all alike
        new["Yield"] = max(0, 1 - sum(new.values())); w = {**{b: s * (1 - free) for b, s in w.items()}, **{f"{side}Bust{name}": s * free for name, s in new.items()}}
        least = sorted([0] * 5 + [*w.values()])[-5]; whole = sum(max(0, s - least) for s in w.values()); return {b: (s - least) / whole for b, s in w.items() if s > least}      # a file keeps four shares
