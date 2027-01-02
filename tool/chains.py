"""What swings: chains of joints, how they carry the points, what pushes them, and how each joint is set. The keys are those of "hang" and "colliders" in parts.json."""
import json, math, os, re
from mathutils import Vector
import fit
from moves import fail, joints
from weights import clamp, mix, rises, rolled, smooth

place = lambda p: Vector((p[0], -p[2], p[1]))   # parts.json has y up and z forward, Blender z up and y back

def along(at, d, ease=clamp):
    """Shares of a chain's joints at the way d along it; None is what the chain hangs from, and the last joint is only the tip."""
    if d <= at[0]: return {None: 1.0}
    i = next((i for i in range(len(at) - 1) if d < at[i + 1]), len(at) - 2); t = ease(min((d - at[i]) / (at[i + 1] - at[i]), 1)); return {(i - 1 if i else None): 1 - t, i: t}

def softly(at, d):
    """As along, but each joint's turn sets in one bone above it and is whole one bone below, half of it at the joint: so a chain that bends runs as one curve. With along it sets in only at the joint; a place half-way down the bone is then pushed aside as well as turned, and the curve turns too far and back again at the next joint."""
    long = [b - a for a, b in zip(at, at[1:])]; done = [1.0, *(smooth((d - a) / (2 * long[i - (i > 0 and d < a)]) + .5) for i, a in enumerate(at[:-1])), 0.0]      # how much of each turn a place has taken, the next never more than the one before
    return {(i - 1 if i else None): a - b for i, (a, b) in enumerate(zip(done, done[1:])) if a - b > 1e-9}

class Chains:
    """Adds joints to bones. weights: piece -> the shares of the joints at a place, None for what the piece hangs from. front: curtain with "thighs" -> how far a place goes with the chains on them. turning: the joints that "shares" puts above the chains, as weights.rolls gives its own."""
    def __init__(self, S, here, meshes, bones): self.S, self.here, self.meshes, self.bones = S, here, meshes, bones; self.made, self.weights, self.front, self.pushers, self.turning = [], {}, {}, {}, {}
    def add(self, name, points, root, K):
        names = [f"{name}_{i}" for i in range(len(points))]
        self.made.append((name, names, K))
        joints(self.bones, {names[i]: (names[i - 1] if i else rolled(root, p, self.bones), p) for i, p in enumerate(points)})
    def hang(self, K, pieces, ease=clamp):
        """One entry: its pieces share one chain, or a curtain of chains, or each goes along a curve of its own."""
        self.there(K["from"], K.get("name", K.get("along")))
        (self.curves if "along" in K else self.curtain if "chains" in K else self.single)(K, pieces, ease)

    def shared(self, name, K, d, p):
        """What a chain at d degrees to the left of straight ahead hangs from: one joint for each thigh of whose turn it takes a share, at the chain's own first place, so that the cloth bends there and not round the hip joint. Neighbours take nearly the same, so none parts from the next."""
        root = K["from"]
        for side, a in (("right", -d), ("left", d)):
            s = next((x + (y - x) * (a - u) / (v - u) for (u, x), (v, y) in zip(K["shares"], K["shares"][1:]) if u <= a <= v), 0)
            if s > 0: b = f"{name}_{side}"; joints(self.bones, {b: (root, p)}); self.turning[b] = (root, p, side + "UpperLeg", round(s, 4), False); root = b
        return root
    def there(self, joint, who):
        if joint not in self.bones: fail([f'{who}: no entry hangs a chain with a joint {joint}, or, for "from", none before it'])
    def heights(self, K, P):
        ends = [max(p.z for p in P), min(p.z for p in P)]; ends = ends[::-1] if K.get("up") else ends; a, b = K.get("start", ends[0]), K.get("end", ends[1]); n = K["joints"]; way = -1 if b < a else 1
        return [a + (b - a) * i / (n - 1) for i in range(n)], way
    def single(self, K, pieces, ease):
        P = [v.co for o in pieces for v in o.data.vertices]; Z, way = self.heights(K, P); half = abs(Z[1] - Z[0]) / 2; line = []
        for z in Z:
            near = [p for p in P if abs(p.z - z) <= half]
            if not near: fail([f"{K['name']}: nothing of {pieces[0].name} lies at height {z:.3f}, where a joint should be"])
            m = sum(near, Vector()) / len(near); line.append(Vector((m.x, m.y, z)))
        self.add(K["name"], line, K["from"], K); at = [z * way for z in Z]
        for o in pieces: self.weights[o.name] = lambda p: {k if k is None else f"{K['name']}_{k}": w for k, w in along(at, p.z * way, ease).items()}
    def curves(self, K, pieces, ease):
        lines = json.load(open(os.path.join(self.here, K["along"]))); of = {}
        for o in pieces:
            fits = [k for k in lines if o.name.startswith(k)]
            if not fits: fail([f'{o.name} goes along a curve, and {K["along"]} has none whose name it begins with: {", ".join(lines)}'])
            of.setdefault(max(fits, key=len), []).append(o)
        for name, line in lines.items():
            if name not in of: continue
            line = [Vector(p) for p in line]; run = [0]; n = K["joints"]
            for a, b in zip(line, line[1:]): run.append(run[-1] + (b - a).length)
            first = next((r for r, p in zip(run, line) if p.z < K["start"]), None) if "start" in K else 0
            if first is None: fail([f"{name}: the curve never comes below its start, {K['start']}"])
            if K.get("soft") and first >= run[-1]: fail([f'{name}: the curve has no length below its start, so there is nothing that "soft" could bend'])
            share = [1 - K.get("closer", 0) * i / max(n - 2, 1) for i in range(n - 1)]; at = [first + (run[-1] - first) * sum(share[:i]) / sum(share) for i in range(n)]
            def spot(d): i = min(next((i for i in range(len(run) - 1) if d <= run[i + 1]), len(run) - 2), len(run) - 2); return line[i].lerp(line[i + 1], (d - run[i]) / max(run[i + 1] - run[i], 1e-9))
            self.add(name, [spot(d) for d in at], K["from"], K); seg = list(zip(line, line[1:], run))
            def weight(p, seg=seg, at=at, name=name):
                best = min(((p - a - (b - a) * (k := clamp((p - a).dot(b - a) / max((b - a).length_squared, 1e-12)))).length, s + k * (b - a).length) for a, b, s in seg)[1]
                return {k if k is None else f"{name}_{k}": w for k, w in (softly(at, best) if K.get("soft") else along(at, best, ease)).items()}
            for o in of[name]: self.weights[o.name] = weight
    def curtain(self, K, pieces, ease):
        name, n, gap = K["name"], K["chains"], math.radians(K.get("gap", 0)); P = [v.co for o in pieces for v in o.data.vertices]; Z, way = self.heights(K, P); near_ = K.get("axis"); root = self.bones[K["from"]][1]; cx, cy = (near_[0], -near_[1]) if near_ else (root.x, root.y)
        turn = lambda p: math.atan2(p.x - cx, cy - p.y) % (2 * math.pi)   # 0 straight ahead, a quarter to its left
        step = (2 * math.pi - gap) / (n - 1) if gap else 2 * math.pi / n; first = gap / 2 if gap else step / 2; sides = []; clear = [c for k in K["pushed_by"] if not self.fits_later(k) for c in self.pusher(k) if c[0]]   # the floor, which has no bone, would only move them outward
        for i in range(n):
            a = first + step * i; out = Vector((math.sin(a), -math.cos(a), 0)); line, r = [], None
            for z in Z:
                near = sorted(math.hypot(p.x - cx, p.y - cy) for p in P if abs(p.z - z) < .02 and abs((turn(p) - a + math.pi) % (2 * math.pi) - math.pi) < step / 2); r = near[len(near) // 2] if near else r
                if r is None: fail([f"{name}: nothing hangs at height {z:.3f}, {math.degrees(a):.0f} degrees from straight ahead, where a joint should be"])
                p = Vector((cx, cy, z)) + out * r
                while clear and fit.room(p, clear) < .006: p = p + out * .002   # clear of what it is tested against
                line.append(p)
            side = math.degrees(min(a, 2 * math.pi - a)) <= K.get("thighs", -1) + 1e-6; sides.append(side); self.add(f"{name}{i}", line, self.shared(f"{name}{i}", K, (math.degrees(a) + 180) % 360 - 180, line[0]) if "shares" in K else K["from"] if not side else "leftUpperLeg" if a < math.pi else "rightUpperLeg", K)   # what the thighs push they carry too
        if "shares" in K and not any(f"{name}{i}_left" in self.turning for i in range(n)): fail([f'{name}: no chain takes a share of a thigh; "shares" gives none where a chain hangs'])
        at = [z * way for z in Z]
        def weight(p):
            f = (turn(p) - first) / step; f = max(0, min(f, n - 1)) if gap else f % n
            i = min(int(f), n - 2 if gap else n - 1); t = f - i; w = {}
            d = p.z * way
            if "shares" in K and at[0] < d < at[1]: d = min(at[0] + 3 * (d - at[0]), at[1])      # with the first joint from a third of the way on (chosen): bent slowly, the cloth would cut through the groin
            for k, s in along(at, d, ease).items():
                for j, q in ((i, 1 - t), ((i + 1) % n, t)): b = k if k is None else f"{name}{j}_{k}"; w[b] = w.get(b, 0) + s * q
            return w
        for o in pieces:
            self.weights[o.name] = weight
            if "thighs" in K: self.front[o.name] = (lambda p: smooth((K["thighs"] + 15 - math.degrees(min(turn(p), 2 * math.pi - turn(p)))) / 30)) if len(set(sides)) > 1 else lambda p: float(sides[0])   # the width of the passage, 30 degrees, was chosen, not tuned

    def above(self, name, P, rows, trunk):
        """How a piece that goes with the skin moves above its chains: rows, the skin's shares, where the thighs carry the chains, and the trunk's behind them, where the skin would make a step at the seat."""
        return [mix({None: 1 - f, **{b: w * f for b, w in row.items()}}, trunk(p)) for p, row in zip(P, rows) for f in [self.front[name](p)]] if name in self.front else rows

    def fits_later(self, name): return any(c.get("fit") == "legs" for c in self.listed(name))   # as thick as the room that the joints at rest leave
    def listed(self, name): c = self.S["colliders"][name]; return c if isinstance(c, list) else [c]
    def pusher(self, name):
        """What a name in "colliders" stands for: (bone, a, b or None, radius) each."""
        if name not in self.pushers: self.pushers[name] = [c for k in self.listed(name) for c in ({"chest": self.chest, "upperArms": self.arms, "legs": lambda k: self.legs(name, k.get("over")), "floor": self.floor, "chains": self.hung}[k["fit"]](k) if "fit" in k else [(k["bone"], place(k["at"]), place(k["to"]) if "to" in k else None, k["radius"])])]
        return self.pushers[name]
    def clothed(self, k, scale=1): return fit.tree([o for o in self.meshes if o.name == "Body" or k["over"] and re.search(k["over"], o.name)], lambda c: True, scale)
    def floor(self, k): return [(None, Vector((0, 0, -100 - self.S.get("lift", 0))), None, 100)]   # on no bone, since all come down with the hips. The writer makes it a plane; the ball, its top level with the floor (100 m, chosen), is for players that know no planes
    def hung(self, k):
        """Capsules on the joints of a curtain that hangs already, for what lies over it. Set back towards its axis by their radius, so that their outer side is the chain's line."""
        of, which = k["of"], k.get("which"); made, chains = [], [(names, K) for name, names, K in self.made if "chains" in K and K["name"] == of and (which is None or int(name[len(of):]) in which)]
        if len(chains) < len(which or [0]): fail([f'a collider lies along chains of the curtain {of}, and no entry before hangs them' + (f': {which}' if which else "")])
        for names, K in chains:
            x, y = (K["axis"][0], -K["axis"][1]) if "axis" in K else self.bones[K["from"]][1].xy
            for a, b in zip(names, names[1:]):
                p, q = self.bones[a][1], self.bones[b][1]; d = (q - p).normalized(); back = Vector((x - p.x, y - p.y, 0)); back = (back - d * back.dot(d)).normalized() * k["radius"]; made.append((a, p + back, q + back, k["radius"]))
        return made
    def chest(self, k):
        U = round(self.bones["head"][1].z / 1.335, 4); t = self.clothed(k, 1 / U); breast = rises(self.S, self.bones, U); made = []
        for a, b, r in fit.fill(fit.seen(t), t, k["count"]):
            a, b, r = Vector(a) * U, None if b is None else Vector(b) * U, float(r) * U; mid = a if b is None else (a + b) / 2
            made.append((("left" if mid.x > 0 else "right") + "Bust" if breast and breast(mid - Vector((0, r, 0))) > .5 else "chest", a, b, r))   # what holds up the front of a breast goes up with it
        return made
    def arms(self, k):
        t = self.clothed(k); made = []
        for side in ("left", "right"):
            a, b = self.bones[side + "UpperArm"][1], self.bones[side + "LowerArm"][1]; a = a.lerp(b, .12); far = [t.ray_cast(a.lerp(b, s) + d * .3, -d) for s in (.1, .3, .5, .7, .9) for d in (Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((0, 1, 0)))]
            made.append((side + "UpperArm", a, b, sorted(.3 - h[3] for h in far if h[0])[4]))
        return made
    def legs(self, name, over):   # each thigh and calf as short capsules as thick as the skin there, or as what covers it, never holding a joint at rest
        layers = [[v.co for o in self.meshes if ok(o.name) for v in o.data.vertices] for ok in (lambda n: n == "Body", lambda n: over and re.search(over, n))]; held = [(self.bones[b][1], K["hit"][0], b) for _, names, K in self.made if name in K["pushed_by"] for b in names[1:]]; made = []
        for side, sx in (("left", 1), ("right", -1)):
            for bone, end, parts in (("UpperLeg", "LowerLeg", ((.12, .4), (.4, .7), (.7, 1))), ("LowerLeg", "Foot", ((0, .35),))):
                a, b = self.bones[side + bone][1], self.bones[side + end][1]
                for f0, f1 in parts:
                    p, q = a.lerp(b, f0), a.lerp(b, f1); thick = [sorted(math.hypot(v.x - (p.x + (q.x - p.x) * t), v.y - (p.y + (q.y - p.y) * t)) for v in P if v.x * sx > .004 and q.z < v.z < p.z for t in [(p.z - v.z) / max(p.z - q.z, 1e-6)]) for P in layers]
                    r, joint = min([(max(far[int(len(far) * .8)] for far in thick if far), "")] + [(fit.room(v, [(None, p, q, 0)]) - least - .001, j) for v, least, j in held])
                    if r <= 0: fail([f'collider {name}: no room is left for it in the {side + bone}, as the joint {joint} lies there at rest: take "{name}" out of "pushed_by" of that chain, or give it a collider of its own'])
                    made.append((side + bone, p, q, r))
        return made

    def springs(self):
        """Gives (chain, centre, names of what pushes it, its joints with their settings) for each chain, and what each of those names stands for."""
        out = []; still = {b for _, names, _ in self.made for b in names}
        for name, names, K in self.made:
            solid = [c for k in K["pushed_by"] for c in self.pusher(k)]
            if late := next((b for b, *_ in solid if b in still), None): fail([f"{name}: {late} pushes it and is hung later, or is its own: a player moves what pushes first"])
            still -= {*names}; low, high = K.get("hit", (0, 0)); at = [self.bones[b][1] for b in names]; joints = []
            for i, b in enumerate(names):   # each as thick as the room it has at rest, so that none starts inside a collider; the pull back grows with the bone's length, or a short bone snaps back and shakes
                j = min(i, len(names) - 2); pull, gravity = (v[min(j, len(v) - 1)] if isinstance(v, list) else v for v in (K["pull"], K["gravity"])); k = pull * (at[j + 1] - at[j]).length * 60; joints.append((b, {"hitRadius": round(max(low, min(high, fit.room(at[j + 1], solid))), 4) if solid else 0, "stiffness": round(k, 3), "gravityPower": round(gravity * k, 3), "gravityDir": [0, -1, 0], "dragForce": K["drag"]}))
            out.append((name, K.get("centre"), K["pushed_by"], joints))
        return out, {k: self.pusher(k) for _, _, by, _ in out for k in by}

def old_hair(S, meshes, chains):
    """The hair still has keys of its own, "guides" and "ring": the same chains, not yet entries in "moves"."""
    G = S.get("guides"); R = S.get("ring")
    if not G: return
    if isinstance(G["pull"], list): fail(['"guides": "pull" is one number here; a list, one for each joint, goes with "hang" in "moves"'])
    of = lambda ok: [o for o in meshes if ok(o.name)]; same = {**{k: G[k] for k in ("pull", "drag", "hit")}, "gravity": .1, "from": "head", "pushed_by": ["head", "neck", "chest", "arms"]}; lines = json.load(open(os.path.join(chains.here, G["file"])))
    chains.hang({**same, "along": G["file"], "joints": G["joints"], "start": G["from"], "closer": G["closer"]}, of(lambda n: n.split("_Art")[0] in lines))
    if R: chains.hang({**same, "name": "back", "chains": R["chains"], "gap": 2 * R["front_gap"], "joints": R["joints"], "start": R["from"], "end": R["to"], "axis": R["centre"]}, of(lambda n: re.search(R["parts"], n)), smooth)
