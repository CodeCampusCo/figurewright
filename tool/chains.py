"""What swings: chains of joints for hair and skirts, how they carry the points, what pushes them, and how each joint is set."""
import json, math, os, re
from mathutils import Vector
import fit
from weights import clamp, smooth

def hang(S, here, meshes, bones):
    """Adds the chains' joints to bones. Gives the springs, the colliders with their groups, both by the names of bones, and what weighs the pieces that hang."""
    weights = {}; legs_ = []
    chains = {}
    def chain(name, points, root="head"):
        chains[name] = [f"{name}_{i}" for i in range(len(points))]
        for i, p in enumerate(points): bones[f"{name}_{i}"] = (root if i == 0 else f"{name}_{i-1}", p)
    def along(points_z, z, up, ease=smooth):
        """Shares of the chain's bones at height z; the last joint is only the tip."""
        zs = points_z if up else [-p for p in points_z]; z = z if up else -z
        if z <= zs[0]: return {"head": 1.0}
        f = next((i + (z - zs[i]) / (zs[i + 1] - zs[i]) for i in range(len(zs) - 1) if z < zs[i + 1]), len(zs) - 1 - 1e-6)
        i = min(int(f), len(zs) - 2); t = ease(f - i)
        before = "head" if i == 0 else i - 1
        return {before: 1 - t, i: t} if i else {"head": 1 - t, 0: t}

    # a lock made along a guide has a chain of its own on that guide, its joints closer together towards the tip
    guides = {k: v for k, v in json.load(open(os.path.join(here, S["guides"]["file"]))).items() if any(o.name.split("_Art")[0] == k for o in meshes)} if "guides" in S else {}
    def guide_weight(line, at, name):
        seg = list(zip(line, line[1:])); start = [0]
        for a, b in seg: start.append(start[-1] + (b - a).length)
        def f(p):
            best = min(((p - a - (b - a) * (k := clamp((p - a).dot(b - a) / max((b - a).length_squared, 1e-12)))).length, s + k * (b - a).length) for (a, b), s in zip(seg, start))[1]
            return {(k if k == "head" else f"{name}_{k}"): w for k, w in along([-x for x in at], -best, False, clamp).items()}
        return f
    for name, line in guides.items():
        G = S["guides"]; line = [Vector(p) for p in line]; run = [0]
        for a, b in zip(line, line[1:]): run.append(run[-1] + (b - a).length)
        from_ = next(r for r, p in zip(run, line) if p.z < G["from"]); n = G["joints"]; share = [(1 - G["closer"] * i / (n - 2)) for i in range(n - 1)]; at = [from_ + (run[-1] - from_) * sum(share[:i]) / sum(share) for i in range(n)]
        def spot(d):
            i = min(next((i for i in range(len(run) - 1) if d <= run[i + 1]), len(run) - 2), len(run) - 2); return line[i].lerp(line[i + 1], (d - run[i]) / max(run[i + 1] - run[i], 1e-9))
        chain(name, [spot(d) for d in at])
        for o in meshes:
            if o.name.split("_Art")[0] == name: weights[o.name] = guide_weight(line, at, name)
    for name, c in S.get("own_chains", {}).items():
        group = [o for o in meshes if re.search(c["parts"], o.name)]
        pts = [v.co for o in group for v in o.data.vertices]; up = c.get("up", False)
        end = max(p.z for p in pts) if up else min(p.z for p in pts); n = c["joints"]
        zs = [c["from"] + (end - c["from"]) * i / (n - 1) for i in range(n)]; half = abs(zs[1] - zs[0]) / 2
        line = []
        for z in zs:
            near = [p for p in pts if abs(p.z - z) < half]; m = sum(near, Vector()) / len(near); line.append(Vector((m.x, m.y, z)))
        chain(name, line)
        for o in group:
            weights[o.name] = lambda p, zs=zs, up=up, name=name: {(k if k == "head" else f"{name}_{k}"): w for k, w in along(zs, p.z, up).items()}

    R = S.get("ring"); back = [o for o in meshes if R and re.search(R["parts"], o.name)]; rays = []
    if back:   # hair without a guide of its own: chains round the head
        cx, cy = R["centre"]
        angle = lambda p: math.degrees(math.atan2(p.x - cx, p.y - cy))   # 0 straight behind
        reach = 180 - R["front_gap"]; n = R["chains"]; n_z = R["joints"]
        rays = [-reach + 2 * reach * i / (n - 1) for i in range(n)]; ring_z = [R["from"] + (R["to"] - R["from"]) * i / (n_z - 1) for i in range(n_z)]
        pts = [v.co for o in back for v in o.data.vertices]
        for i, a in enumerate(rays):
            line = []
            for z in ring_z:
                near = sorted(math.hypot(p.x - cx, p.y - cy) for p in pts if abs(p.z - z) < 0.02 and abs(angle(p) - a) < reach / (n - 1))
                r = near[len(near) // 2] if near else math.hypot(line[-1].x - cx, line[-1].y - cy)
                line.append(Vector((cx + math.sin(math.radians(a)) * r, cy + math.cos(math.radians(a)) * r, z)))
            chain(f"back{i}", line)
        def ring_weight(p):
            f = clamp((angle(p) + reach) / (2 * reach)) * (n - 1); i = min(int(f), n - 2); t = f - i; w = {}
            for k, s in along(ring_z, p.z, False).items():
                if k == "head": w["head"] = w.get("head", 0) + s
                else:
                    for j, q in ((i, 1 - t), (i + 1, t)): w[f"back{j}_{k}"] = s * q
            return w
        for o in back: weights[o.name] = ring_weight
    fitted = []
    if guides:   # what the clothes and the skin fill, on the chest and on the upper arms
        skin = [o for o in meshes if o.name == "Body"]; worn = skin + [o for o in meshes if re.search(S["guides"]["cloth"], o.name)]
        all_ = fit.tree(worn, lambda c: True); fitted = [("chest", Vector(a), None if b is None else Vector(b), float(r)) for a, b, r in fit.fill(fit.seen(all_), all_, S["guides"]["colliders"])]
        for side in ("left", "right"):
            a, b = bones[side + "UpperArm"][1], bones[side + "LowerArm"][1]; a = a.lerp(b, .12); far = [all_.ray_cast(a.lerp(b, k) + d * .3, -d) for k in (.1, .3, .5, .7, .9) for d in (Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((0, 1, 0)))]
            fitted.append((side + "UpperArm", a, b, sorted(.3 - h[3] for h in far if h[0])[4]))
        solid = [(b, Vector(a), Vector(t) if t else None, r) for b, a, t, r in S.get("colliders", [])[:2]] + fitted
        for i, a in enumerate(rays):   # the ring's joints stand clear of what they are tested against
            d = Vector((math.sin(math.radians(a)), math.cos(math.radians(a)), 0))
            for b in chains[f"back{i}"]:
                p = bones[b][1]
                while fit.room(p, solid) < .006: p = p + d * .002
                bones[b] = (bones[b][0], p)
    hung = S.get("skirt", {}).get("chains") if any(re.search(S["skirt"]["parts"], o.name) for o in meshes if "skirt" in S) else None
    if hung:   # a skirt hangs from the hips by chains all round; the legs push it from inside
        K = S["skirt"]; cloth = [v.co for o in meshes if re.search(K["parts"], o.name) for v in o.data.vertices]; hem = min(p.z for p in cloth); hz = [K["from"] + (hem - K["from"]) * i / (K["joints"] - 1) for i in range(K["joints"])]; turn = lambda p: math.atan2(p.x, -p.y) % (2 * math.pi)
        for i in range(hung):
            a = 2 * math.pi * (i + .5) / hung; line = []
            for z in hz:
                near_ = sorted(math.hypot(p.x, p.y) for p in cloth if abs(p.z - z) < .02 and abs((turn(p) - a + math.pi) % (2 * math.pi) - math.pi) < math.pi / hung); r = near_[len(near_) // 2]; line.append(Vector((math.sin(a) * r, -math.cos(a) * r, z)))
            chain(f"skirt{i}", line, "hips" if math.cos(a) < K.get("follow", 2) else "leftUpperLeg" if a < math.pi else "rightUpperLeg")   # the front is carried by the thighs, the back hangs from the hips
        def skirt_chain_weight(p):
            f = (turn(p) / (2 * math.pi) * hung - .5) % hung; i = int(f) % hung; t = f - int(f); w = {}
            for k, s in along(hz, p.z, False, clamp).items():
                if k == "head": w["hips"] = w.get("hips", 0) + s
                else:
                    for j, q in ((i, 1 - t), ((i + 1) % hung, t)): w[f"skirt{j}_{k}"] = w.get(f"skirt{j}_{k}", 0) + s * q
            return w
        weights.update((o.name, skirt_chain_weight) for o in meshes if re.search(K["parts"], o.name))
        # each thigh and calf as short capsules as thick as the skin there
        skin_ = [v.co for o in meshes if o.name == "Body" for v in o.data.vertices]
        for side, sx in (("left", 1), ("right", -1)):
            for bone, end in (("UpperLeg", "LowerLeg"), ("LowerLeg", "Foot")):
                a, b = bones[side + bone][1], bones[side + end][1]
                for f0, f1 in (((.12, .4), (.4, .7), (.7, 1)) if bone == "UpperLeg" else ((0, .35),)):
                    p, q = a.lerp(b, f0), a.lerp(b, f1); far = sorted(math.hypot(v.x - (p.x + (q.x - p.x) * t), v.y - (p.y + (q.y - p.y) * t)) for v in skin_ if v.x * sx > .004 and q.z < v.z < p.z for t in [(p.z - v.z) / max(p.z - q.z, 1e-6)]); J = [bones[b][1] for c in chains if c.startswith("skirt") for b in chains[c][1:]]; gap = lambda v: (v - (p + (q - p) * max(0, min(1, (v - p).dot(q - p) / (q - p).length_squared)))).length
                    legs_.append((side + bone, p, q, min([far[int(len(far) * .8)]] + [gap(v) - K["hit"][0] - .001 for v in J])))   # never holding a joint at rest
    tuned = bool(chains) and "guides" in S
    table = [(b, Vector(a), Vector(t) if t else None, r) for b, a, t, r in S.get("colliders", [])]; plain = len(table); table += fitted; worn_ = len(table); table += legs_ if hung else []
    def swing(b, names):
        """The pull back to rest grows with the bone's length: the same pull on a short bone snaps it back and it shakes."""
        G = S["skirt"] if names[0].startswith("skirt") else S["guides"]; i = min(names.index(b), len(names) - 2); k = G["pull"] * (bones[names[i + 1]][1] - bones[names[i]][1]).length * 60; return {"stiffness": round(k, 3), "gravityPower": round(G.get("gravity", .1) * k, 3), "dragForce": G["drag"]}
    if tuned:   # each joint is as thick as the room it has at rest, so that none starts inside a collider
        near = table[:2] + table[plain:worn_]; near_of = lambda c: table[worn_:] if c.startswith("skirt") else near; low, high = S["guides"]["hit"]; hit = {a: round((lambda lo, hi: max(lo, min(hi, fit.room(bones[b][1], near_of(c)))))(*(S["skirt"]["hit"] if c.startswith("skirt") else (low, high))), 4) for c in chains for a, b in zip(chains[c], chains[c][1:] + chains[c][-1:])}; print("HIT least", {c: min(hit[b] for b in chains[c]) for c in chains})
    group = lambda c: 2 if c.startswith("skirt") else 1 if tuned else 0
    centre = lambda c: S["skirt"].get("centre") if c.startswith("skirt") else None
    loose = lambda c: {"hitRadius": 0.008, "stiffness": 1.1 if c == "loop" else 0.7, "gravityPower": 0 if c == "loop" else 0.12, "gravityDir": [0, -1, 0], "dragForce": 0.45}
    springs = [(c, centre(c), group(c), [(b, {**loose(c), **({"hitRadius": hit[b], **swing(b, names)} if tuned else {})}) for b in names]) for c, names in chains.items()]
    groups = [("body", range(plain)), ("clothed", [0, 1, *range(plain, worn_)]), ("legs", range(worn_, len(table)))]
    return springs, table, groups, weights
