"""How each piece moves: reads "moves" in parts.json. The first entry that fits a piece counts, and a piece that none fits fails the build."""
import math, re, sys

OWN = "^(Body$|Neck$|Hand_|Finger_)"   # the names that the tool's own part makers give: these need no entry
GONE = "whole wear stiff legs body digits skirt own_chains".split()
JOINT = ".+_[0-9]+"   # a joint of a chain, such as skirt10_2, for what rests on something that swings; whether there is one shows once the chains are made
number = lambda least, most: lambda v: type(v) in (int, float) and least <= v <= most
whole = lambda least: lambda v: type(v) is int and v >= least
each = lambda ok: lambda v: ok(v) or isinstance(v, list) and v and all(map(ok, v))   # one for the whole chain, or one for each joint, the last for those that follow
triple = lambda v: isinstance(v, list) and len(v) == 3 and all(map(number(-10, 10), v))
HANG = {"name": lambda v: isinstance(v, str) and re.fullmatch("[A-Za-z]+", v), "from": None, "joints": whole(2), "chains": whole(2), "along": lambda v: isinstance(v, str), "start": number(-10, 10), "end": number(-10, 10), "up": lambda v: v is True, "soft": lambda v: type(v) is bool, "gap": number(0, 359), "axis": lambda v: isinstance(v, list) and len(v) == 2 and all(map(number(-10, 10), v)),
    "thighs": number(0, 180), "shares": lambda v: isinstance(v, list) and len(v) > 1 and all(isinstance(p, list) and len(p) == 2 and number(-180, 180)(p[0]) and number(0, 1)(p[1]) for p in v) and all(a[0] < b[0] for a, b in zip(v, v[1:])) and v[0][1] == v[-1][1] and (v[0][1] == 0 or v[-1][0] - v[0][0] == 360), "closer": number(0, .99), "centre": None, "pull": each(number(0, 10)), "gravity": each(number(0, 100)), "drag": number(0, 1), "pushed_by": lambda v: isinstance(v, list) and all(isinstance(k, str) for k in v), "hit": lambda v: isinstance(v, list) and len(v) == 2 and all(map(number(0, 1), v)) and v[0] <= v[1]}   # None: a bone
def hang(K, say, S, bones):
    if not isinstance(K, dict): return say('"hang" holds keys and values')
    for k, v in K.items():
        if k not in HANG: say(f'"hang" has no key "{k}"; it has {", ".join(HANG)}')
        elif HANG[k] is None and v not in bones and not (k == "from" and re.fullmatch(JOINT, str(v))): say(f'"{k}": there is no bone {v!r}')
        elif HANG[k] and not HANG[k](v): say(f'"{k}" cannot be {v!r}')
    for k in ("from", "joints", "pull", "gravity", "drag", "pushed_by", *([] if "along" in K else ["name"]), *(["hit"] if K.get("pushed_by") else [])):
        if k not in K: say(f'"hang" needs "{k}"')
    for k in ("pull", "gravity"):
        if isinstance(K.get(k), list) and whole(2)(K.get("joints")) and len(K[k]) >= K["joints"]: say(f'"{k}" has {len(K[k])} values for {K["joints"] - 1} joints: the last of a chain is only its tip')
    for k, ok in (("along", not K.keys() & {"chains", "name", "end", "up"}), ("gap", "chains" in K), ("axis", "chains" in K), ("thighs", "chains" in K), ("shares", "chains" in K and "thighs" not in K), ("up", "chains" not in K), ("soft", "along" in K), ("closer", "along" in K and K.get("joints", 0) > 2)):
        if k in K and not ok: say(f'"{k}" does not go with the other keys: a curtain has "chains", with "gap", "axis" and "thighs" or "shares"; curves have "along", with "closer" from 3 joints on and "soft"; one chain has neither')
    if K.keys() & {"thighs", "shares"} and K.get("from") != "hips": say('"thighs" and "shares" go with "from": "hips" only')
    if K.get("chains") == 2 and not K.get("gap"): say("a curtain closed all round needs 3 chains or more")
    for k in K.get("pushed_by", []) if HANG["pushed_by"](K.get("pushed_by", [])) else []:
        if k not in S.get("colliders", {}): say(f'pushed_by: "colliders" has no "{k}"')
def grip(e, say, bones):
    """Where a hand holds the piece: "name", "at" (the middle of the grasp), "up" (along the handle), "front" (the side that strikes)."""
    G = e["grip"]
    if e.get("with") not in ("leftHand", "rightHand") or "hang" in e: say('"grip" needs "with": "leftHand" or "rightHand", and no "hang"')
    if not isinstance(G, dict) or G.keys() != {"name", "at", "up", "front"} or not all(triple(G[k]) for k in ("at", "up", "front")): return say('"grip" needs "name", "at", "up" and "front", the last three of three numbers each')
    if not HANG["name"](G["name"]) or G["name"] in (*bones, "Face", "Hair", "Clothes", "Armature"): say(f'"grip" cannot have the name {G["name"]!r}: letters only, and not what the file calls something else')
    long = [math.hypot(*G[k]) for k in ("up", "front")]
    if not all(long): say('"up" and "front" need a direction, not three zeros')
    elif abs(sum(a * b for a, b in zip(G["up"], G["front"]))) > .001 * long[0] * long[1]: say('"up" and "front" do not stand at right angles')
FITS = {"chest": {"fit", "over", "count"}, "upperArms": {"fit", "over"}, "legs": {"fit", "over"}, "floor": {"fit"}, "chains": {"fit", "of", "which", "radius"}}
def colliders(S, bones):
    wrong = []
    for name, L in S.get("colliders", {}).items():
        for c in L if isinstance(L, list) else [L]:
            good = isinstance(c, dict) and (c.get("fit") in FITS and FITS[c["fit"]] - {"legs": {"over"}, "chains": {"which"}}.get(c["fit"], set()) <= c.keys() <= FITS[c["fit"]] and (c["fit"] != "chains" or HANG["name"](c["of"]) and number(.001, 2)(c["radius"]) and ("which" not in c or isinstance(c["which"], list) and c["which"] and all(whole(0)(i) for i in c["which"]) and len({*c["which"]}) == len(c["which"]))) if "fit" in c else {"bone", "at", "radius"} <= c.keys() <= {"bone", "at", "to", "radius"} and c["bone"] in bones and triple(c["at"]) and triple(c.get("to", c["at"])) and number(.001, 2)(c["radius"]))
            if not good: wrong.append(f'collider {name}: {c} is neither {{"bone", "at", "to", "radius"}} with a bone there is, nor {{"fit": "chest", "over", "count"}}, {{"fit": "upperArms", "over"}}, {{"fit": "legs"}} with or without "over", {{"fit": "floor"}}, nor {{"fit": "chains", "of", "radius"}} with or without "which"')
    return wrong
def own_joints(S, bones, person):
    """"joints" in parts.json: name -> (what it hangs from, its place in Blender's axes, its constraint or None). person: the bones that a motion turns. Each may name only what stands before it, and no bone of the body hangs from one, so nothing can wait for itself. What begins with left gets its mirror."""
    out, wrong, off = {}, [f"bone {b} hangs from {bones[b][0]}, which is no bone of the body" for b in person if bones[b][0] not in (None, *person)], []
    for name, e in S.get("joints", {}).items():
        say = lambda what: wrong.append(f"joint {name}: {what}")
        kind, c = next(((k, e[k]) for k in ("aim", "roll") if k in e), (None, None)) if isinstance(e, dict) else (None, None); share = c[-1] if isinstance(c, list) and len(c) == (3 if kind == "aim" else 2) else 1
        if not HANG["name"](name) or name in ("Face", "Hair", "Clothes", "Armature"): say("a name is letters only, and not what the file calls something else"); continue
        if not isinstance(e, dict) or e.keys() - {kind} != {"from", "at"} or not isinstance(e["from"], str) or not triple(e["at"]): say('it needs "from", a bone, and "at", three numbers; "aim" or "roll" may stand beside them'); continue
        if kind and not (isinstance(c, list) and len(c) in ((2, 3) if kind == "aim" else (1, 2)) and isinstance(c[0], str) and number(0, 1)(share) and (kind == "roll" or c[1] in ("x", "-x", "y", "-y", "z", "-z"))): say('"aim" is [whom, axis, share], the axis one of x, -x, y, -y, z, -z; "roll" is [whom, share]; the share, 0 to 1, may be left out'); continue
        for side in ("left", "right") if name.startswith("left") else ("",):
            own = lambda s: side + s[4:] if side and s.startswith("left") else s
            n, above, (x, y, z) = own(name), own(e["from"]), e["at"]; x *= -1 if side == "right" else 1; then = None
            if n in bones or n in out: say(f"there is a {n} already")
            if above not in person and above not in out: say(f"no bone of the body and no joint before it is called {above}")
            if kind:
                whom = own(c[0]); then = kind, whom, {"rollAxis": "X", "weight": share}
                if whom not in person and whom not in out: say(f"it cannot follow {whom}: that is no bone of the body and no joint before it")
                elif whom in out and out[whom][2]: say(f"it cannot follow {whom}, which itself follows another")
                elif kind == "aim":
                    way, axis = (-1 if c[1][0] == "-" else 1) * (-1 if side == "right" and c[1][-1] == "x" else 1), c[1][-1]; a, b, up = out[whom][1] if whom in out else bones[whom][1]; to = (a - x, up - y, -b - z); then = kind, whom, {"aimAxis": ("Positive" if way > 0 else "Negative") + axis.upper(), "weight": share}
                    if not 0 < way * to["xyz".index(axis)] >= max(map(abs, to)): say(f"in the T-pose its axis {c[1]} is not the one that points at {whom}")
                    else: off.append(f"{n} {share * math.degrees(math.acos(min(1, way * to['xyz'.index(axis)] / math.hypot(*to)))):.1f}")
            out[n] = above, (x, -z, y), then
    fail(wrong)
    if off: print("MOVES joints that aim turn in the T-pose already, by degrees:", ", ".join(off))
    return out
def fail(wrong):
    if wrong: sys.exit("\n".join("MOVES " + w for w in wrong))
def joints(bones, new):
    """Puts joints that the tool makes among the bones: name -> (what it hangs from, its place). Blender cuts a name after 63 bytes."""
    fail([f'the tool makes a joint "{n}": that name is taken or longer than 63 bytes, so rename the bone or what hangs' for n in new if n in bones or len(n.encode()) > 63]); bones.update(new)

def sort(S, names, others, bones):
    """names: the pieces that need an entry. others: those that have their weights already. Gives (piece, its entry, the pieces it is like), each after those it is like."""
    moves = S.get("moves", []); wrong = colliders(S, bones) + [f'"{k}" is no longer read: say it in "moves"' for k in GONE if k in S] + ([f'"lift" is metres, from 0 to 1, and cannot be {S["lift"]!r}'] if "lift" in S and not number(0, 1)(S["lift"]) else [])
    for i, e in enumerate(moves):
        say = lambda what: wrong.append(f"entry {i + 1} ({e.get('parts')}): {what}")
        for k in e:
            if k not in ("parts", "with", "like", "by", "hang", "grip", "release"): say(f'there is no key "{k}"')
        if "parts" not in e: say('"parts" is missing')
        if len(e.keys() & {"with", "like", "by", "hang"}) != 1 and e.keys() & {"with", "like", "by", "hang"} not in ({"with", "hang"}, {"like", "hang"}): say('give "with", "like", "by" or "hang"; "hang" goes together with "with" or "like", which then says how the piece moves above its chain')
        if "hang" in e: hang(e["hang"], say, S, bones)
        if "grip" in e: grip(e, say, bones)
        if "release" in e and ("grip" not in e or type(e["release"]) is not bool): say('"release" is true or false, and goes with "grip"')
        if "with" in e and e["with"] not in ("skin", "place", "trunk", *bones) and not re.fullmatch(JOINT, str(e["with"])): say(f'"with" is skin, place, trunk or a bone, and there is no bone "{e["with"]}"')
        for k in ("parts", "like"):
            try: re.compile(e.get(k, ""))
            except re.error as x: say(f'"{k}" is not a pattern: {x}')
    fail(wrong); mine = {}; held = [e for e in moves if "grip" in e]
    for what, of in (("the hand", lambda e: e["with"]), ("the name", lambda e: e["grip"]["name"])):
        for one in sorted({x for x in map(of, held) if [*map(of, held)].count(x) > 1}): wrong.append(f"two things have a grip with {what} {one}: a hand holds one thing, and each has a name of its own")
    for i, e in enumerate(moves):
        fits = [n for n in names if re.search(e["parts"], n)]; took = [n for n in fits if n not in mine]; mine.update((n, e) for n in took)
        if fits and not took: wrong.append(f"entry {i + 1} ({e['parts']}) never counts: entries before it take {', '.join(fits[:4])}")
        print("MOVES", i + 1, *(f"{k} {e[k]}," for k in ("with", "like", "by", "hang") if k in e), *([len(took), "pieces:", *took] if took else ["WARNING: no piece fits", e["parts"]]))
    wrong += [f'no entry fits {n}: add one with "with" (skin, trunk or a bone), "like" (another piece) or "hang"' for n in names if n not in mine]
    for n, e in mine.items():
        for k in e.get("hang", {}).get("pushed_by", []):
            for c in (lambda c: c if isinstance(c, list) else [c])(S["colliders"][k]):
                if c.get("over") and re.search(c["over"], n): wrong.append(f"{n} hangs and is pushed by {k}, which is fitted over it")
    like = {n: [m for m in (*names, *others) if m != n and re.search(e["like"], m)] for n, e in mine.items() if "like" in e}
    wrong += [f"{n} is like {mine[n]['like']}, which names no other piece" for n, near in like.items() if not near]
    wrong += [f'{n} is like {m}, which a hand holds: let the entry with "grip" name it too' for n, near in like.items() for m in near if "grip" in mine.get(m, {})]
    done = []
    def visit(n, way):
        if n in way: fail(["these are like each other in a loop: " + ", ".join([*way[way.index(n):], n])])
        if n in mine and n not in done: [visit(m, [*way, n]) for m in like.get(n, [])]; done.append(n)
    for n in names: visit(n, [])
    fail(wrong); return [(n, mine[n], like.get(n, [])) for n in done]
