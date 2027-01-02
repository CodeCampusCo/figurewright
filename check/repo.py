"""Is the tool itself in order? Needs no character, no Blender and no browser: python3 with numpy, git, bash and node 22.15 or later.

    python3 check/repo.py

An OK or FAULT line for each question; ends with 1 when one is a FAULT. A question that found nothing to look at is one too. GitHub runs the same for every pull request (.github/workflows/check.yml)."""
import base64, hashlib, json, os, re, resource, shutil, socket, struct, subprocess, sys, tempfile, urllib.error, urllib.request, zlib
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lift, look, made_up, mends, pose, stances, through

os.chdir(os.path.join(HERE, ".."))
run = lambda *a, **how: subprocess.run(a, capture_output=True, text=True, **how)
FILES = [f for f in run("git", "ls-files", "-z", "--cached", "--others", "--exclude-standard").stdout.split("\0") if os.path.isfile(f)]
of = lambda *ends: [f for f in FILES if f.endswith(ends)]
text = lambda f: open(f, encoding="utf-8").read()
angle = lambda m: np.degrees(np.arccos(np.clip((np.trace(m) - 1) / 2, -1, 1)))

# Each question yields its faults, and SEEN for everything it looked at.
SEEN = None


def syntax():
    for f in of(".py"):
        yield SEEN
        try: compile(text(f), f, "exec")
        except SyntaxError as e: yield f"{f}: {e}"
    for ends, how in (((".sh",), ("bash", "-n")), ((".js", ".mjs"), ("node", "--input-type=module", "--check", "-"))):      # given a module's name, node --check lets faults through
        for f in of(*ends):
            yield SEEN
            if (r := run(*how, input=text(f))).returncode: yield f"{f}: {r.stderr.strip()[:300]}"


def data():
    for f in of(".json"):
        yield SEEN
        try: json.loads(text(f))
        except ValueError as e: yield f"{f}: {e}"
    if not (motions := json.loads(text("motions/motions.json"))): yield "motions.json names no motion"
    for m in motions:
        for part in m["files"]:
            if f"motions/{part['file']}.vrma" not in FILES: yield f"{m['id']}: no file {part['file']}.vrma"
        if "of" in m and "group" in m: yield f"{m['id']}: a second button for {m['of']}"
    if not any("group" in m for m in motions): yield "the preview shows no motion"


def alone(script):
    """A check that runs by itself."""
    yield SEEN
    if (r := run(sys.executable, script)).returncode: yield (r.stdout + r.stderr).strip()[-300:]


def mouth(): return alone("check/mouth.py")


def behind(): return alone("check/mouth_inside.py")


def laid(): return alone("check/mesh.py")


def locks(): return alone("check/locks.py")


def motions():
    """A joined motion has to stand as its files do on their own, and a file as its keys say."""
    def apart(a, b):      # degrees, and hundredths of the hips' height
        if (a[1] is None) != (b[1] is None) or a[0].keys() != b[0].keys(): return np.inf
        return max([angle(a[0][bone].T @ b[0][bone]) for bone in a[0]] + ([] if a[1] is None else [100 * np.linalg.norm(a[1] - b[1])]))
    for id, m in pose.motions().items():
        start, parts = 0, pose.clips(id)
        for n, (clip, long) in enumerate(parts):
            for (node, path), (times, values) in clip.keys.items():
                yield SEEN
                half, bone, rest = len(times) // 2, clip.bones[node], clip.rest[node]
                a, b = clip.pose(times[0]), clip.pose(times[half])
                if path == "rotation":
                    r = pose.turn(rest)
                    if angle((a[0][bone].T @ b[0][bone]).T @ r @ pose.matrix(values[0]).T @ pose.matrix(values[half]) @ r.T) > .1: yield f"{id}, file {n + 1}: {bone} does not turn as its keys say"
                elif bone == "hips":
                    above = clip.rest[clip.above[node]][:3, :3] if node in clip.above else np.eye(3)
                    if b[1] is None or np.linalg.norm(b[1] - a[1] - above @ (values[half] - values[0]) / rest[1, 3]) > .001: yield f"{id}, file {n + 1}: the hips do not move as their keys say"
            for t in (.01, long / 2, long - .01):
                if apart(pose.moment(id, start + t), clip.pose(min(t, clip.duration))) > .1: yield f"{id}: at {start + t:.2f} s it does not stand as file {n + 1} does at {t:.2f} s"
            start += long
        for more in (.4, 3.7):
            t, (clip, long) = start + more, parts[-1]
            if apart(pose.moment(id, t), pose.moment(id, more % start) if m.get("loop") else clip.pose(min(long, clip.duration))) > .1: yield f"{id}: wrong at {t:.2f} s, {more} s past its end"


def own():
    """In a folder of its own: a user's motions in local/motions are served and played when named, and nothing else there; without them the preview gets an empty list and no error."""
    with tempfile.TemporaryDirectory() as home:
        for folder in ("check", "motions", "preview", "tool"): shutil.copytree(folder, os.path.join(home, folder), ignore=shutil.ignore_patterns("out", "__pycache__"))
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        def got(path):
            try: return urllib.request.urlopen(f"http://127.0.0.1:{port}/{path}", timeout=10).read()
            except urllib.error.HTTPError as e: return e.code
        figure = os.path.join(home, "made-up.vrm")
        made_up.figure().save(figure)
        place = lambda *asked: run("node", os.path.join(home, "check/swing.mjs"), figure, input=json.dumps([{"motion": id, "t": .4} for id in asked]))
        check = lambda name, *more: run(sys.executable, os.path.join(home, "check", name), *more)
        server = subprocess.Popen([sys.executable, os.path.join(home, "preview/serve.py"), str(port)], stdout=subprocess.PIPE, text=True)
        try:
            server.stdout.readline()      # it says so when it listens
            yield SEEN
            if got("local/motions/motions.json") != b"[]": yield "without own motions the preview gets no empty list"
            os.makedirs(os.path.join(home, "characters/somebody"))
            if got("characters/somebody/sheet.json") != b"null": yield "what a character need not have is an error"
            for path in ("characters/somebody/out/somebody.vrm", "characters/somebody/typo/sheet.json", "characters/nobody/sheet.json"):
                if got(path) != 404: yield f"{path} is not missing"
            os.makedirs(os.path.join(home, "local/motions"))
            clip = json.loads(text("motions/motions.json"))[1]
            shutil.copy(f"motions/{clip['files'][0]['file']}.vrma", os.path.join(home, "local/motions/mine.vrma"))
            with open(os.path.join(home, "local/motions/motions.json"), "w") as f: json.dump([{**clip, "id": "mine", "files": [{"file": "mine"}]}, {**clip, "id": "stand", "files": [{"file": "mine"}]}], f)
            os.makedirs(os.path.join(home, "local/motions/folder.vrma"))
            for name in ("secret.txt", "motions/page.html", "motions/folder.vrma/index.html"):
                with open(os.path.join(home, "local", name), "w") as f: f.write("secret")
            yield SEEN
            if b'"mine"' not in (got("local/motions/motions.json") or b"") or got("local/motions/mine.vrma") in (403, 404): yield "own motions are not served"
            for path in ("local/secret.txt", "local/motions/page.html", "local/motions/", "local/motions/folder.vrma/"):
                if got(path) != 404: yield f"{path} is served"
        finally:
            server.terminate()
            server.wait()
        yield SEEN
        if (r := place("mine", clip["id"])).returncode: yield f"swing.mjs does not play an own motion: {r.stderr.strip()[-300:]}"
        elif len({json.dumps(p) for p in json.loads(r.stdout)}) != 1: yield "swing.mjs: an own motion stands otherwise than the same clip of the tool"
        if (r := check("look.py", figure, os.path.join(home, "out.png"), "mine", ".4")).returncode: yield f"look.py does not play an own motion: {(r.stdout + r.stderr).strip()[-300:]}"
        if (r := check("look.py", figure, os.path.join(home, "out.png"), "pose*leftUpperArm_0_0_40", "0")).returncode: yield f"look.py does not show a pose made by hand: {(r.stdout + r.stderr).strip()[-300:]}"
        if "arms-overhed" not in (r := check("look.py", figure, os.path.join(home, "out.png"), "pose*arms-overhed*leftUpperArm_0_0_40", "0")).stderr or not r.returncode: yield "look.py does not say what it does not know in a pose made by hand"
        if "mine" in json.loads(check("pose.py", "moments").stdout): yield "the checks play an own motion that nobody named"
        yield SEEN
        if "No motion" not in place("nobody").stderr: yield "swing.mjs does not say that it knows no such motion"
        for name, more in (("look.py", ["nobody", ".4"]), ("through.py", ["nobody"])):
            if "no motion nobody" not in (r := check(name, figure, os.path.join(home, "out.png"), *more)).stderr or not r.returncode: yield f"{name} does not say that it knows no such motion"
        for broken in ("null", "[null]", "no list"):
            yield SEEN
            with open(os.path.join(home, "local/motions/motions.json"), "w") as f: f.write(broken)
            if (r := check("look.py", figure, os.path.join(home, "out.png"), clip["id"], ".4")).returncode: yield f"with the own list {broken} a motion of the tool does not play: {r.stderr.strip()[-200:]}"
            if (r := place("t-pose")).returncode: yield f"with the own list {broken} swing.mjs does not hold the T-pose: {r.stderr.strip()[-200:]}"
            if "local/motions/motions.json cannot be read" not in check("look.py", figure, os.path.join(home, "out.png"), "mine", ".4").stderr: yield f"nobody says that the own list {broken} cannot be read"


def swung(file, asked):
    """pose.swung, for which no answer is a fault here."""
    try: places = pose.swung(file, asked)
    except SystemExit as e: raise RuntimeError(e)
    if places is None: raise RuntimeError("nothing swings without node 22.15 or later")
    return places


def compared(home, file, vrm, id, t, hung, last):
    """check/pose.py, run as check/pose.sh does, passes what agrees and finds a joint behind a spring that stands in its place but is turned."""
    told, still = (lambda m: m.T.ravel().tolist()), pose.stand(vrm, *pose.moment(id, t))
    at = vrm.g["extensions"]["VRMC_vrm"]["humanoid"]["humanBones"]["hips"]["node"]
    json.dump({}, open(os.path.join(home, "none"), "w"))
    for degrees, means in ((0, 0), (5, 1)):
        turned = hung[[n["name"] for n in vrm.g["nodes"]].index(last)].copy()
        turned[:3, :3] = turned[:3, :3] @ pose.matrix(np.array([*(np.eye(3)[0] * np.sin(np.radians(degrees / 2))), np.cos(np.radians(degrees / 2))]))
        for name, places in (("stands", {"hips": told(still[at])}), ("held", {last: told(turned)})): json.dump({id: [[t, places]]}, open(os.path.join(home, name), "w"))
        r = subprocess.run([sys.executable, os.path.join(HERE, "pose.py"), file, os.path.join(home, "stands"), os.path.join(home, "held"), os.path.join(home, "none")], capture_output=True, text=True)
        if (", held" not in r.stdout) or ("OFF" in r.stdout) != means: yield f"a joint behind a spring, turned by {degrees} degrees from where it should be: {r.stdout[-200:] + r.stderr[-200:]}"


def in_a_row():
    """However many joints follow one another, check/pose.py gets to the last, and it turns as the first does."""
    with tempfile.TemporaryDirectory() as home:
        figure = made_up.figure()
        for k in range(1500): figure.bone[f"row{k}"] = figure.roll(f"row{k}", "chest", (0, 1.3, .2), f"row{k - 1}" if k else "leftLowerArm", 1, "rotation")
        last, file = figure.bone["row1499"], os.path.join(home, "row.vrm")
        for k in range(1500): del figure.bone[f"row{k}"]
        figure.save(file)
        yield SEEN
        vrm = pose.Glb(file)
        now = pose.stand(vrm, {"leftLowerArm": pose.matrix(np.array([0, np.sin(.5), 0, np.cos(.5)]))})
        if abs(angle(now[vrm.above[last]][:3, :3].T @ now[last][:3, :3]) - np.degrees(1)) > .2: yield "the last does not turn with the first"


def swings():
    """The preview's own player, run in node on a made-up figure, puts the bones where check/pose.py has them, and lets the hair swing."""
    with tempfile.TemporaryDirectory() as home:
        file = os.path.join(home, "made-up.vrm")
        figure = made_up.figure()
        aims, chained = [], []
        rolls = [figure.roll(f"{side}{bone}Twist", side + bone, (way * x, 1.3, 0), side + end, share) for side, way in (("left", 1), ("right", -1)) for bone, end, x, share in (("UpperArm", "LowerArm", .3, .4), ("LowerArm", "Hand", .5, .8))]
        rolls += [figure.roll(side + "LowerArmBend", side + "UpperArm", (way * .4, 1.3, 0), side + "LowerArm", .5, "rotation") for side, way in (("left", 1), ("right", -1))]
        for side, way in (("left", 1), ("right", -1)):      # as a garment hangs on an arm: one points at the elbow, one on it at a mark below the chest, one on that at what stands on the first
            hung = ((f"{side}Sling", side + "UpperArm", (way * .16, 1.3, 0), side + "LowerArm", 1, "PositiveX" if way > 0 else "NegativeX"), (f"{side}Upright", f"{side}Sling", (way * .25, 1.3, 0), f"{side}Below", 1, "NegativeY"), (f"{side}Cuff", f"{side}Upright", (way * .25, 1.2, 0), f"{side}Mark", .4, "PositiveY"))
            figure.bone[f"{side}Below"] = figure.node(f"{side}Below", figure.bone["chest"], (way * .25, -1.7, 0))
            for name, bone, at, source, share, axis in hung:
                if source.endswith("Mark"): figure.bone[source] = figure.node(source, figure.bone[f"{side}Sling"], (way * .25, 1.4, 0))
                figure.bone[name] = figure.roll(name, bone, at, source, share, "aim", axis)
                aims.append(figure.bone[name])
            for name, source, share, kind in ((f"{side}AfterCuff", f"{side}AfterSling", 1, "roll"), (f"{side}AfterSling", f"{side}LowerArm", .5, "rotation")):      # the first follows what follows another, and stands before it in the file
                figure.bone.setdefault(source, len(figure.nodes) + 1)
                chained.append(figure.roll(name, side + "UpperArm", (way * .2, 1.3, 0), source, share, kind, "Y"))
        figure.bone["roll"] = rolls[1]
        figure.chain("tassel", "roll", [(.5, 1.3 - .05 * i, 0) for i in range(5)], hitRadius=.01, stiffness=.1, gravityPower=.2, dragForce=.05)      # swings long, so a wrong beginning is still seen at the end
        plain = figure.chain("plain", "leftHand", [(.7, 1.3 - .05 * i, 0) for i in range(5)], stiffness=.1, gravityPower=.2, dragForce=.05)
        apart = figure.chain("apart", "leftHand", [(.7, 1.3 - .025 * i, 0) for i in range(9)], stiffness=.1, gravityPower=.2, dragForce=.05)[::2]
        figure.springs[-1]["joints"] = figure.springs[-1]["joints"][::2]      # its joints have a node between them
        figure.bone["swinging"] = plain[1]
        follower = figure.roll("follower", "chest", (0, 1.3, .2), "swinging", .5, "rotation")
        del figure.bone["roll"], figure.bone["swinging"]
        for name in [k for k in figure.bone if re.search("(Sling|Upright|Cuff|Below|Mark)$", k)]: del figure.bone[name]
        figure.save(file)
        vrm, asked = pose.Glb(file), [(id, t) for id in pose.motions() for t in pose.moments(id)]
        hung = swung(file, [{"motion": id, "t": t} for id, t in asked])
        if not {follower, *plain} <= pose.on_springs(vrm) or {*rolls, *aims, *chained, *figure.bone.values()} & pose.on_springs(vrm): yield "what swings, or follows what swings, is not told from the rest"
        bones, tip = [b["node"] for b in vrm.g["extensions"]["VRMC_vrm"]["humanoid"]["humanBones"].values()], next(i for i, n in enumerate(vrm.g["nodes"]) if n["name"] == "hair2_8")
        most = rolled = led = 0
        for (id, t), now in zip(asked, hung):
            yield SEEN
            here = pose.stand(vrm, *pose.moment(id, t))
            far = np.linalg.norm(now[:, :3, 3] - here[:, :3, 3], axis=1)
            for i in rolls + aims + chained:
                if i in chained[::2]: led = max(led, angle(vrm.own(i)[:3, :3].T @ np.linalg.inv(now[vrm.above[i]][:3, :3]) @ now[i][:3, :3]))
                if i in rolls: rolled = max(rolled, angle(now[i][:3, :3].T @ now[vrm.above[i]][:3, :3]))
                if (off := angle(now[i][:3, :3].T @ here[i][:3, :3])) > .2: yield f"{id} at {t:.2f} s: {vrm.g['nodes'][i]['name']} is turned {off:.1f} degrees from where the player has it"
            most = max(most, far[tip])
            if far[bones].max() > pose.OFF: yield f"{id} at {t:.2f} s: a bone is {1000 * far[bones].max():.1f} mm away from where the player has it"
        if most < .05: yield "the hair hangs stiff"
        if rolled < 45: yield f"no joint takes up more than {rolled:.0f} degrees of roll"
        if led < 20: yield f"no joint that follows a follower turns by more than {led:.0f} degrees"
        yield from compared(home, file, vrm, *asked[0], hung[0], vrm.g["nodes"][follower]["name"])
        first = {"motion": asked[0][0], "t": asked[0][1]}
        about = lambda axis, degrees: pose.matrix(np.array([*(np.eye(3)[axis] * np.sin(np.radians(degrees / 2))), np.cos(np.radians(degrees / 2))]))
        for before in ({"motion": "walk-forward", "t": .9, "caught": True}, {"turns": {"leftHand": about(0, 120).ravel().tolist()}}):
            if np.abs(swung(file, [before, first])[1] - hung[0]).max() > 1e-9: yield f"what was asked before changes the answer: {list(before)[0]}"
        for now in swung(file, [{"motion": "twist", "t": t, "caught": True} for t in (.5, 1.2)]):
            if (off := np.abs(now[plain, :3, 3] - now[apart, :3, 3]).max()) > 1e-6: yield f"a chain with nodes between its joints swings {1000 * off:.1f} mm otherwise than one without"
        bent = [{"leftLowerArm": about(1, -b) @ about(0, r), "rightLowerArm": about(0, r) @ about(2, b)} for b, r in ((150, 0), (100, 80), (170, 170))]
        over = [{"leftHand": about(2, 180) @ about(0, more), "rightHand": about(1, 180) @ about(0, more)} for more in (0, 30, -100)] + bent      # hands tipped right over, where the roll could be told in many ways
        for turns, now in zip(over, swung(file, [{"turns": {b: m.ravel().tolist() for b, m in t.items()}} for t in over])):
            here = pose.stand(vrm, turns)
            if (off := max(angle(now[i][:3, :3].T @ here[i][:3, :3]) for i in rolls + aims + chained)) > .2: yield f"with a hand tipped right over or an elbow bent far a joint is turned {off:.1f} degrees from where the player has it"


def soled():
    """A figure on soles of LIFT metres, which its file names, goes down in a crouch by its leg alone: in the player and in check/pose.py its hips stay higher by the soles' share than those of one of the same height without soles."""
    LIFT = .12
    hips = {}
    with tempfile.TemporaryDirectory() as home:
        for lift in (0, LIFT):
            figure, file = made_up.figure(), os.path.join(home, "made-up.vrm")
            if lift: figure.nodes[figure.bone["hips"]]["extras"] = {"lift": lift}
            figure.save(file)
            vrm, i = pose.Glb(file), figure.bone["hips"]
            hips[lift] = {"player": swung(file, [{"motion": "crouch", "t": .4}])[0][i][1, 3], "check/pose.py": pose.stand(vrm, *pose.moment("crouch", .4))[i][1, 3]}
    share = pose.moment("crouch", .4)[1][1]
    for who in hips[0]:
        yield SEEN
        if abs(hips[LIFT][who] - hips[0][who] - LIFT * (1 - share)) > 1e-4: yield f"{who}: on soles of {1000 * LIFT:.0f} mm the hips are {1000 * (hips[LIFT][who] - hips[0][who]):.0f} mm higher in the crouch, not {1000 * LIFT * (1 - share):.0f}"


def refused():
    """check/file.py takes a made-up file with a joint that rolls, or with a spring that hangs from another, and names what is wrong with it once it is spoilt."""
    arm = lambda f, **how: f.roll(**{"name": "leftLowerArmTwist", "bone": "leftLowerArm", "at": (.5, 1.3, 0), "source": "leftHand", "share": .4, **how})
    def constraint(f, change): change(f.nodes[arm(f)]["extensions"]["VRMC_node_constraint"]["constraint"])
    def fed(f, back=False):
        """One joint follows another that follows the hand, or with back the first."""
        f.bone["first"] = first = arm(f); second = arm(f, name="second", source="first"); del f.bone["first"]
        if back: f.nodes[first]["extensions"]["VRMC_node_constraint"]["constraint"]["roll"]["source"] = second
    def aims(f, how="", **mend):
        """One that points at the elbow, and on it one that points at a mark under it. how: "below", the second points at what hangs from it, "round", the first does."""
        f.bone["sling"] = f.roll("sling", "chest", (.16, 1.3, 0), "leftLowerArm", 1, "aim", "PositiveX"); f.bone["mark"] = f.node("mark", f.bone["sling"], (.25, 1, 0)); f.bone["upright"] = f.roll("upright", "sling", (.25, 1.3, 0), "mark", .5, "aim", "NegativeY"); f.bone["below"] = f.node("below", f.bone["upright"], (.25, 1.2, 0))
        c = lambda name: f.nodes[f.bone[name]]["extensions"]["VRMC_node_constraint"]["constraint"]["aim"]
        if how in ("below", "round"): c({"below": "upright", "round": "sling"}[how])["source"] = f.bone["below"]
        c("upright").update(mend)
        for k in ("sling", "mark", "upright", "below"): del f.bone[k]
    def person(f): f.bone["leftLowerArm"] = arm(f)
    def spring(f, centre=None, skip=False, on=-1):
        """A spring below joint `on` of a first one. centre: which joint of its own. skip: the first one leaves out that joint."""
        first = f.chain("carries", "hips", [(0, y, .3) for y in (.9, .8, .7)]); f.bone["on"] = first[on]; own = f.chain("carried", "on", [(0, y, .3) for y in (.6, .5)]); del f.bone["on"]
        if centre is not None: f.springs[-1]["center"] = own[centre]
        if skip: f.springs[-2]["joints"].pop(on); f.springs[-1]["joints"].insert(0, {"node": first[on]})
    def own_centre(f): first = f.chain("alone", "hips", [(0, .9, .3), (0, .8, .3)]); f.springs[-1]["center"] = first[0]
    for what, spoil in ((None, arm), (None, spring), (None, own_centre), ("is or hangs from a joint of spring", lambda f: spring(f, centre=0)), ("shares joint", lambda f: spring(f, on=1, skip=True)), ("not finite", lambda f: f.chain("heavy", "hips", [(0, .9, .3), (0, .8, .3)], gravityPower=float("inf"))), (None, fed), ("waits for itself", lambda f: fed(f, True)), ("a joint that only helps the skin", person), ("points at nodes 9999", lambda f: constraint(f, lambda c: c["roll"].update(source=9999))),
                        ("points at nodes True", lambda f: aims(f, source=True)), ("one of roll, aim or rotation", lambda f: constraint(f, lambda c: c.update(aim={"source": 1, "aimAxis": "PositiveX"}))), ("has the axis", lambda f: constraint(f, lambda c: c["roll"].update(rollAxis="W"))), (None, aims), ("waits for itself", lambda f: aims(f, "below")), ("waits for itself", lambda f: aims(f, "round")), ("has the axis", lambda f: aims(f, aimAxis="Y")), ("has the specVersion", lambda f: f.nodes[arm(f)]["extensions"]["VRMC_node_constraint"].update(specVersion="0.9")), ("has a weight of", lambda f: constraint(f, lambda c: c["roll"].update(weight=1.4))), ("has a weight of", lambda f: constraint(f, lambda c: c["roll"].update(weight=True)))):
        yield SEEN
        with tempfile.TemporaryDirectory() as home:
            figure, file = made_up.figure(), os.path.join(home, "made-up.vrm")
            spoil(figure)
            figure.save(file)
            r = run(sys.executable, "-I", "check/file.py", file)
            if what is None and r.returncode: yield "refuses a sound file: " + (r.stdout + r.stderr).strip()[:300]
            if what and what not in r.stdout + r.stderr: yield f"does not say '{what}': " + (r.stdout + r.stderr).strip()[:300]


def covered():
    """A cover goes into a finished file and leaves all else as it was; a picture that cannot be one is refused, and check/file.py names one that is spoilt."""
    import cover, draw
    with tempfile.TemporaryDirectory() as home:
        file, before = os.path.join(home, "made-up.vrm"), os.path.join(home, "before.vrm"); made_up.figure().save(before)
        def picture(name, high, wide): draw.save(np.full((high, wide, 3), 200.), os.path.join(home, name)); return open(os.path.join(home, name), "rb").read()
        good, wide = picture("good.png", 8, 8), picture("wide.png", 8, 9)
        def parts(f): b = open(f, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; return json.loads(b[20:20 + n]), b[28 + n:]
        def put(b):
            shutil.copy(before, file); open(os.path.join(home, "given"), "wb").write(b); return run(sys.executable, "-I", "tool/cover.py", file, os.path.join(home, "given"))
        was, old = parts(before)
        yield SEEN
        r = put(good); now, data = parts(file); said = run(sys.executable, "-I", "check/file.py", file)
        if r.returncode or said.returncode or "cover 8 x 8" not in said.stdout: yield f"{r.stderr}{said.stdout}{said.stderr}"; return
        i = now["images"].pop(); v = now["bufferViews"].pop(); at = v["byteOffset"]
        if i["mimeType"] != "image/png" or data[at:at + v["byteLength"]] != good or data[:len(old)] != old: yield "not in the file as given, or the rest of the data moved"
        del now["images"], now["extensions"]["VRMC_vrm"]["meta"]["thumbnailImage"]; now["buffers"] = was["buffers"]
        if now != was: yield "something else in the file changed"
        if os.stat(file).st_mode != os.stat(before).st_mode: yield "others may no longer read the file, or more may"
        if not run(sys.executable, "-I", "tool/cover.py", file, os.path.join(home, "good.png")).returncode: yield "a second cover is taken"
        whole = open(before, "rb").read()
        for what, b in (("one that is not square", wide), ("half a picture", good[:len(good) // 2]), ("one with a wrong byte", good[:40] + bytes([good[40] ^ 1]) + good[41:]), ("one without its picture", good[:33] + good[-12:]), ("one with an empty picture", good[:33] + b"\0\0\0\0IDAT" + struct.pack(">I", zlib.crc32(b"IDAT")) + good[-12:]), ("no picture", b"GIF89a"), ("a JPEG", b"\xff\xd8\xff\xe0")):
            yield SEEN
            r = put(b)
            if not r.returncode or not r.stderr.startswith("COVER") or open(file, "rb").read() != whole: yield f"{what} is not refused, or not plainly: {r.stderr}"
        long = open(before, "ab"); long.write(struct.pack("<II", 4, 0x58585858) + b"more"); long.close()
        yield SEEN
        if not (r := put(good)).returncode or not r.stderr.startswith("COVER"): yield f"a file with a further block of data is not refused, or not plainly: {r.stderr}"
        open(before, "wb").write(whole); shutil.copy(before, file); there = sorted(os.listdir(home)); most = len(whole) // 2      # as on a full disk
        yield SEEN
        if not run(sys.executable, "-I", "tool/cover.py", file, os.path.join(home, "good.png"), preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_FSIZE, (most, most))).returncode or open(file, "rb").read() != whole or sorted(os.listdir(home)) != there: yield "a write that fails harms the file, or leaves something behind"
        put(good); b = open(file, "rb").read(); at = b.rindex(good) + 40; open(file, "wb").write(b[:at] + bytes([b[at] ^ 1]) + b[at + 1:])
        yield SEEN
        if "FAULT the cover" not in run(sys.executable, "-I", "check/file.py", file).stdout: yield "check/file.py does not see a spoilt cover"
        for bad in (None, "0", 0.5, 7):
            yield SEEN
            g, data = parts(before); g["extensions"]["VRMC_vrm"]["meta"]["thumbnailImage"] = bad; j = json.dumps(g).encode(); j += b" " * (-len(j) % 4)
            open(file, "wb").write(b"glTF" + struct.pack("<III", 2, 28 + len(j) + len(data), len(j)) + b"JSON" + j + struct.pack("<I", len(data)) + b"BIN\0" + data); r = run(sys.executable, "-I", "check/file.py", file)
            if "FAULT meta.thumbnailImage" not in r.stdout or r.stderr: yield f"check/file.py does not name a thumbnailImage of {bad!r}: {r.stdout}{r.stderr[-200:]}"


def unseen():
    """tool/lean.py on a made-up head with a mark on its edge, whose normals nobody sees: first the mark moves beside the head, then one point of the head, then nothing. Every change of a normal is a real one, so that one lost or spoilt is seen; once the shapes share one table of them, once the head has no material. Then check/file.py is given the file with a table that is spoilt."""
    import lean
    figure = made_up.figure()
    head, (_, at, out, weights, faces) = next((i, p) for i, p in enumerate(figure.parts) if p[0] == "Face/skin")
    figure.parts.append(("Face/hair", np.vstack([at[:2], at[:2] + [0, .1, 0]]), out[:4], weights[:4], np.array([0, 1, 2, 2, 1, 3])))
    beside = [{0, 1}, {int(k) for f in faces.reshape(-1, 3) if 40 in f for k in f}, set()]      # the points of the head whose normals change
    lone, turns = np.zeros(at.shape), np.linspace(.1, .2, at.size).reshape(at.shape)
    lone[40] = .01
    figure.shapes = {head: [(m, turns) for m in (0 * lone, lone, 0 * lone)], len(figure.parts) - 1: [([[0, 0, 0]] * 2 + [[0, y, 0]] * 2, turns[:4]) for y in (.01, 0, 0)]}
    def share(skin):
        for t in skin["targets"]: t["NORMAL"] = skin["targets"][0]["NORMAL"]
    with tempfile.TemporaryDirectory() as home:
        file = os.path.join(home, "made-up.vrm"); figure.save(file)
        def write(g, data): j = json.dumps(g).encode(); j += b" " * (-len(j) % 4); open(file, "wb").write(b"glTF" + struct.pack("<III", 2, 28 + len(j) + len(data), len(j)) + b"JSON" + j + struct.pack("<I", len(data)) + b"BIN\0" + data)
        was = pose.Glb(file); face = next(i for i, m in enumerate(was.g["meshes"]) if "targets" in m["primitives"][0])
        for how, change in (("one table for all shapes", share), ("a head without a material", lambda skin: skin.pop("material")), ("as it is", lambda skin: None)):
            yield SEEN
            g = json.loads(json.dumps(was.g)); change(g["meshes"][face]["primitives"][0])
            try: data = lean.shapes(g, was.data, [m["name"] == "hair" for m in g["materials"]])
            except KeyError as e: yield f"{how}: no {e}"; continue
            write(g, data); now = pose.Glb(file); skin, mark = now.g["meshes"][face]["primitives"]
            if any("NORMAL" in t for t in mark["targets"]): yield f"{how}: normals that nobody sees are still in the shapes"
            for k, (t, near) in enumerate(zip(skin["targets"], beside)):
                want = np.zeros(at.shape, "<f4"); want[list(near)] = turns[list(near)]
                if "NORMAL" not in t or (now.table(t["NORMAL"]) != want).any(): yield f"{how}: shape {k} changes the head's normals otherwise than before beside what moves, and not at all elsewhere"
            for m, n in zip(was.g["meshes"], now.g["meshes"]):
                for p, q in zip(m["primitives"], n["primitives"]):
                    for a, b in [(p["attributes"], q["attributes"]), ({"indices": p["indices"]}, q), *(({"POSITION": t["POSITION"]}, u) for t, u in zip(p.get("targets", []), q.get("targets", [])))]:
                        for name, i in a.items():
                            if (was.table(i) != now.table(b[name])).any(): yield f"{how}: {name} has changed"
            named = [d["bufferView"] for a in now.g["accessors"] for d in (a, *(a.get("sparse", {}).get(k, {}) for k in ("indices", "values"))) if "bufferView" in d]
            if sorted(named) != list(range(len(now.g["bufferViews"]))) or len(data) >= len(was.data): yield f"{how}: data that nothing uses is still in the file"
        sound, which = json.dumps(g), {"normals": skin["targets"][1]["NORMAL"], "joints": g["skins"][0]["inverseBindMatrices"]}
        def over(key, values):      # other numbers in the place of the first ones
            def change(a, g, data): at = g["bufferViews"][a["sparse"][key]["bufferView"]]["byteOffset"]; data[at:at + len(values)] = values
            return change
        def view(key, **how): return lambda a, g, data: g["bufferViews"][a["sparse"][key]["bufferView"]].update(how)
        def falling(a, g, data):      # the joints' matrices over themselves, the first of them twice
            g["bufferViews"] += [{"buffer": 0, "byteOffset": len(data), "byteLength": 4}, {"buffer": 0, "byteOffset": g["bufferViews"][a["bufferView"]]["byteOffset"], "byteLength": 128}]; data += bytes(4)
            a["sparse"] = {"count": 2, "indices": {"bufferView": len(g["bufferViews"]) - 2, "componentType": 5123}, "values": {"bufferView": len(g["bufferViews"]) - 1}}; g["buffers"][0]["byteLength"] = len(data)
        def ajar(a, g, data):      # the same numbers, by two offsets that are right only together
            v = g["bufferViews"][a["sparse"]["values"]["bufferView"]]; v["byteOffset"] -= 1; v["byteLength"] += 1; a["sparse"]["values"]["byteOffset"] = 1
        for of_, what, change in (("normals", None, lambda *_: None), ("normals", "points at bufferViews 9999", lambda a, *_: a["sparse"]["indices"].update(bufferView=9999)), ("normals", "points at bufferViews 9999", lambda a, *_: a["sparse"]["values"].update(bufferView=9999)), ("normals", "do not rise", over("indices", struct.pack("<2H", 41, 24))), ("normals", "do not rise", over("indices", struct.pack("<2H", 24, 24))),
                                  ("normals", "do not rise, or reach past", lambda a, *_: a.update(count=40)), ("normals", "reaches past the end of its bufferView", lambda a, *_: a["sparse"].update(count=a["sparse"]["count"] + 9)), ("normals", "missing or impossible", lambda a, *_: a["sparse"].update(count=0)), ("normals", "missing or impossible", lambda a, *_: a["sparse"].pop("values")), ("normals", "missing or impossible", lambda a, *_: a["sparse"].update(indices=None)), ("normals", "not finite", over("values", struct.pack("<f", float("nan")))),
                                  ("normals", "begins between two numbers", lambda a, *_: a["sparse"].update(count=a["sparse"]["count"] - 1, values={**a["sparse"]["values"], "byteOffset": 1})), ("normals", "a byteStride", view("values", byteStride=12)), ("normals", "a byteStride", view("indices", byteStride=4)), ("normals", "bufferView is null", lambda a, *_: a["sparse"]["indices"].update(bufferView=None)), ("normals", "bufferView is null", lambda a, *_: (a.pop("sparse"), a.update(bufferView=None))), ("joints", "do not rise", falling),
                                  ("normals", "points at bufferViews [0]", lambda a, *_: a["sparse"]["indices"].update(bufferView=[0])), ("normals", "scene is null", lambda a, g, data: g.update(scene=None)), ("normals", "or a target", view("values", target=34962)), ("normals", "begins between two numbers", ajar)):
            yield SEEN
            g, spoilt = json.loads(sound), bytearray(data); change(g["accessors"][which[of_]], g, spoilt); write(g, bytes(spoilt)); r = run(sys.executable, "-I", "check/file.py", file)
            if r.stderr or (what or "OK") not in r.stdout or bool(what) != bool(r.returncode): yield f"check/file.py does not say '{what or 'OK'}': {(r.stdout + r.stderr).strip()[-200:]}"


def dressed():
    """tool/build.sh with a stand-in for Blender: all outfits of a character, each part made once, each outfit from its own list into its own folder and with its own cover, and all that are built in the page's list, each with a picture of the file that is there."""
    import draw
    with tempfile.TemporaryDirectory() as root:
        for folder in ("tool", "check"): shutil.copytree(folder, os.path.join(root, folder), ignore=shutil.ignore_patterns("out", "__pycache__"))
        home, index, log = os.path.join(root, "characters/mira"), os.path.join(root, "characters/index.json"), os.path.join(root, "log"); os.makedirs(os.path.join(home, "outfits"))
        def put(name, what): open(os.path.join(home, name), "w").write(json.dumps(what))
        put("parts.json", {"source": ["out/body.glb", "out/skirt.glb"], "after": [["skirt"]]}); put("outfits/long.json", {"source": ["out/body.glb", "out/gown.glb"], "after": [["gown"]]}); put("../index.json", ["mira", "mirabel"])
        made_up.figure().save(os.path.join(root, "figure")); draw.save(np.full((8, 8, 3), 200.), os.path.join(home, "outfits/long.png"))
        open(os.path.join(root, "blender"), "w").write(f'#!/bin/bash\n[[ "$*" != *tool/outfits.py* ]] || {{ while [ "$1" != --python ]; do shift; done; exec "{sys.executable}" "${{@:2}}"; }}\nwhile [ "$1" != -- ]; do shift; done; [ $# = 2 ] || shift\n[[ ! -f "{root}/broken" || $2 != *.vrm ]] || exit 1\necho "${{@:2}}" >> "{log}"; cp "{root}/figure" "$2"\n'); os.chmod(os.path.join(root, "blender"), 0o755)
        def build(*a):
            open(log, "w").close(); r = run("bash", os.path.join(root, "tool/build.sh"), *a, env={**os.environ, "BLENDER": os.path.join(root, "blender")})
            return r.returncode, text(log).replace(os.path.realpath(home) + "/", "").replace(home + "/", "").splitlines(), json.load(open(index))
        first, other = "out/mira.vrm", "out/long/mira.vrm outfits/long.json"
        for asked, *want in ((["mira"], 0, ["out/body.glb", "out/skirt.glb", first], ["mira", "mirabel"]),
                             (["mira/long", "gown"], 0, ["out/gown.glb", other], ["mira", "mira/long", "mirabel"]),
                             (["mira/all"], 0, ["out/body.glb", "out/skirt.glb", first, "out/gown.glb", other], ["mira", "mira/long", "mirabel"]),
                             (["mira/all", "gown"], 0, [first, "out/gown.glb", other], ["mira", "mira/long", "mirabel"]),
                             (["mira/short"], 1, [], ["mira", "mira/long", "mirabel"])):
            yield SEEN
            if (got := [*build(*asked)]) != want: yield f"build.sh {' '.join(asked)}: {got}, not {want}"
        yield SEEN
        covers = [b"thumbnailImage" in open(os.path.join(home, f), "rb").read() for f in (first, other.split()[0])]
        if covers != [False, True]: yield f"covers in the first outfit and the other: {covers}, not only in the other, which has one"
        drawn = lambda: json.load(open(os.path.join(home, "out/outfits.json"))); build("mira/all"); was = drawn(); png = base64.b64decode(was["long"]["picture"].split(",")[1]); open(os.path.join(root, "a.png"), "wb").write(png)
        yield SEEN
        if [*was] != ["", "long"] or any(e["build"] != hashlib.sha256(open(os.path.join(home, "out", o, "mira.vrm"), "rb").read()).hexdigest()[:8] for o, e in was.items()): yield f"the pictures are not of the files that are there: {[(o, e['build']) for o, e in was.items()]}"
        if (share := (draw.load(os.path.join(root, "a.png")) < 250).any(2).mean()) < .1: yield f"the picture of an outfit is all but empty: {share:.3f} of it"
        made_up.figure(tight="legs").save(os.path.join(root, "figure")); build("mira/long"); now = drawn()
        yield SEEN
        if now[""] != was[""] or now["long"]["build"] == was["long"]["build"] or now["long"]["picture"] == was["long"]["picture"]: yield "an outfit that was built anew keeps its old picture, or the other one loses its own"
        open(os.path.join(root, "broken"), "w").close(); failed = build("mira/long"); os.remove(os.path.join(root, "broken"))
        yield SEEN
        if not failed[0] or failed[2] != ["mira", "mirabel"] or [*drawn()] != [""]: yield f"an outfit whose build failed stays on the page: {failed[2]}, pictures of {[*drawn()]}"
        shutil.copy(os.path.join(root, "a.png"), os.path.join(root, "figure")); refused = build("mira/long")
        yield SEEN
        if not refused[0] or refused[2] != ["mira", "mirabel"] or [*drawn()] != [""]: yield f"an outfit whose file check/file.py refuses gets onto the page: {refused[2]}, pictures of {[*drawn()]}"
        made_up.figure().save(os.path.join(root, "figure"))
        open(index, "w").write("spoilt")
        yield SEEN
        if not run("bash", os.path.join(root, "tool/build.sh"), "mira", env={**os.environ, "BLENDER": os.path.join(root, "blender")}).returncode: yield "a list that cannot be read does not fail the build"
        put("../index.json", ["mira", "mirabel"])
        for name in ("all", "long way", "..long"): shutil.copy(os.path.join(home, "outfits/long.json"), os.path.join(home, f"outfits/{name}.json"))
        shutil.copy(os.path.join(home, "outfits/long.json"), os.path.join(home, "aside.json")); shutil.rmtree(os.path.join(home, "out")); there = sorted(os.listdir(home))
        for name in ("all", "First", "long way", "..long", "../aside"):
            yield SEEN
            r = run("bash", os.path.join(root, "tool/build.sh"), "mira/" + name, env={**os.environ, "BLENDER": os.path.join(root, "blender")})
            if not r.returncode or "cannot be called" not in r.stdout or sorted(os.listdir(home)) != there: yield f"an outfit called {name!r} is not refused plainly before anything is written: {r.stdout}{r.stderr}"
        for name in ("all", "long way", "..long"): os.makedirs(os.path.join(home, "out", name)); shutil.copy(os.path.join(root, "figure"), os.path.join(home, "out", name, "mira.vrm"))
        yield SEEN
        if (now := build("mira/long")[2]) != ["mira", "mira/long", "mirabel"]: yield f"the page's list holds a name that the build refuses: {now}"
        os.remove(os.path.join(home, "outfits/long.json"))
        yield SEEN
        if (now := build("mira")[2]) != ["mira", "mirabel"]: yield f"an outfit that is gone stays in the page's list: {now}"


def comes_through():
    """check/through.py on made-up skirts, at one moment of a walk: tight ones that move with the legs or stay with the hips, long ones that begin too low or not. The one that stays with the hips also wound inside out. The bounds lie far from what each gives (0, 5328, 5328, 0, 10013). Then a wider one over the first, both sunk into the legs, the wider one deeper (2534)."""
    long = {"chains": 24, "joints": 14, "wider": .03}
    with tempfile.TemporaryDirectory() as home:
        for most, least, how in ((50, 0, {"tight": "legs"}), (None, 1000, {"tight": "stiff"}), (None, 1000, {"tight": "stiff", "inside_out": True}), (0, 0, {"start": .82, **long}), (None, 100, {"start": .7, **long})):
            yield SEEN
            file = os.path.join(home, "skirt.vrm")
            figure = made_up.figure(**{k: v for k, v in how.items() if k != "inside_out"})
            if "inside_out" in how: figure.parts = [(mesh, at, -out, weights, faces[::-1]) if mesh == "Clothes/skirt" else (mesh, at, out, weights, faces) for mesh, at, out, weights, faces in figure.parts]
            figure.save(file)
            hung, vrm = swung(file, [{"motion": "walk", "t": .4}]), through.Dressed(file)
            points = vrm.stand(hung[0])
            n = sum(len(vrm.through(points, yaw, pitch)[0]) for yaw in through.YAWS for pitch in through.PITCHES)
            if n < least or most is not None and n > most: yield f"{how}: {n} pixels of skin came through"
        yield SEEN
        apart = [p - [0, 0, .5] if skin else p for p, skin in zip(points, vrm.skin)]      # the body half a metre before its skirt
        if n := len(vrm.through(apart, 0, 0)[0]): yield f"{n} pixels of skin that touches no cloth count as through it"
        yield SEEN
        figure = made_up.figure(tight="legs")
        mesh, at, *rest = next(p for p in figure.parts if p[0] == "Clothes/skirt")
        figure.parts.append(("Clothes/coat", at * [1.06, 1, 1.1], *rest))
        figure.save(file)
        vrm = through.Dressed(file)
        back = {"skirt": .06, "coat": .1}      # metres
        sunk = [p + [0, 0, back.get(vrm.g["materials"][part["material"]]["name"], 0)] for p, (_, part) in zip(vrm.stand(vrm.worlds()), vrm.parts)]
        if (n := len(vrm.through(sunk, 0, 0)[0])) < 1000: yield f"two skirts, the wider one deeper in the legs: {n} pixels of skin came through"


def tones():
    """check/look.py on two strips before a made-up figure that face forwards and each other: both lie in the light, though the side they face is the inner one of the two. A bone that mirrors is refused."""
    figure = made_up.figure()
    corners, out = [], []
    for side in (-1, 1):
        corners += [(.15 * side + s * .03, y, .4 + s * .03 * side) for y in (1.2, 1) for s in (-1, 1)]
        out += [(-side / 2 ** .5, 0, 1 / 2 ** .5)] * 4
    figure.parts.append(("Clothes/coat", np.array(corners), np.array(out), [{figure.bone["chest"]: 1}] * 8, np.array([0, 2, 1, 1, 2, 3, 4, 6, 5, 5, 6, 7])))
    with tempfile.TemporaryDirectory() as home:
        file = os.path.join(home, "strips.vrm")
        figure.save(file)
        vrm = look.Vrm(file)
        head, chest = figure.bone["head"], figure.bone["chest"]
        figure.parts = [(*shape, [{chest if k == head else k: v for k, v in w.items()} for w in weights], faces) for *shape, weights, faces in figure.parts]
        figure.save(file)
        if look.Vrm(file).head is not None: yield "a head is found where nothing hangs on one"
    for m in vrm.g["materials"]:
        if m["name"] == "coat": m.update(pbrMetallicRoughness={"baseColorFactor": [1, 0, 0, 1]}, extensions={"VRMC_materials_mtoon": {"shadeColorFactor": [0, 0, 1]}})
    yield SEEN
    p = vrm.picture({}, 0, np.array([0, -1.1, 0]), .5, 200, 1)
    light, shade = ((p == c).all(2).sum() for c in ([255, 0, 0], [0, 0, 255]))
    if shade or not light: yield f"{light} pixels in the light, {shade} in the shade"
    stood = vrm.worlds()
    vrm.face({}, stood=stood)
    stood[figure.bone["chest"]] = stood[figure.bone["chest"]] @ np.diag([-1, 1, 1, 1])
    try: vrm.face({}, stood=stood)
    except pose.Unread: return
    yield "a bone that mirrors is not refused"


def bends():
    """Seen from the bone above, in the T-pose: an elbow takes the forearm forwards and never up or down, a knee takes the shin backwards and never sideways."""
    for id, p in stances.poses().items():
        for share in (.25, .5, .75, 1):
            turns = stances.stance(id, share)
            for bone, along, never, way in (("leftLowerArm", [1, 0, 0], 1, 1), ("rightLowerArm", [-1, 0, 0], 1, 1), ("leftLowerLeg", [0, -1, 0], 0, -1), ("rightLowerLeg", [0, -1, 0], 0, -1)):
                if bone not in {**stances.poses()["stand"]["turns"], **p["turns"]}: continue
                yield SEEN
                if bone not in turns:
                    yield f"{id} at {share}: {bone} is not turned"
                    continue
                now = turns[bone] @ along
                if abs(now[never]) > .01: yield f"{id} at {share}: {bone} bends {np.degrees(np.arcsin(abs(now[never]))):.0f} degrees sideways"
                if now[2] * way < -.01: yield f"{id} at {share}: {bone} bends the wrong way"


def lifts():
    """The lifted set says what check/lift.py makes of the old one, and leaves every arm where it pointed."""
    fours = [side + bone for side in ("left", "right") for bone in ("Shoulder", "UpperArm")]
    apart = lambda a, b, bones: max(angle(a.get(bone, np.eye(3)).T @ b.get(bone, np.eye(3))) for bone in bones) if bones else 0
    arm = lambda turns, side: turns.get(side + "Shoulder", np.eye(3)) @ turns.get(side + "UpperArm", np.eye(3))
    motions, poses = pose.motions(), stances.poses()
    for id, all_ in [(id, motions) for id, m in motions.items() if "of" not in m] + [(id, poses) for id, p in poses.items() if "of" not in p and lift.posed(p)]:
        if id + "-lifted" not in all_: yield f"{id} has no lifted one: python3 check/lift.py set"
    pairs = [(f"{id} at {t:.2f} s", pose.moment(m["of"], t)[0], pose.moment(id, t)[0]) for id, m in motions.items() if "of" in m for t in np.arange(.1, sum(long for _, long in pose.clips(id)), .2)]
    pairs += [(f"{id} at {share}", stances.stance(p["of"], share), stances.stance(id, share)) for id, p in poses.items() if "of" in p for share in (.5, 1)]
    for what, old, new in pairs:
        yield SEEN
        if not what.endswith(" at 0.5") and (off := apart(lift.lifted(old), new, fours)) > 1: yield f"{what}: a shoulder is {off:.1f} degrees from what check/lift.py gives"      # between two keys a file is up to .9 off; chosen
        if (off := max(angle(arm(old, side).T @ arm(new, side)) for side in ("left", "right"))) > 1: yield f"{what}: an arm is turned away by {off:.1f} degrees"
        if (off := apart(old, new, {*old, *new} - {*fours})) > .1: yield f"{what}: something besides the shoulders is turned by {off:.1f} degrees"


def tries():
    """check/mends.py in a folder of its own: how often may one try?"""
    with tempfile.TemporaryDirectory() as home:
        for f in ("check/mends.py", "motions/poses.json"):
            os.makedirs(os.path.join(home, os.path.dirname(f)), exist_ok=True)
            shutil.copy(f, os.path.join(home, f))
        def allowed(name, faults, end="kept"):      # how many of these tries, one after another
            os.makedirs(os.path.join(home, "characters", name))
            call = lambda *a: run(sys.executable, os.path.join(home, "check/mends.py"), name, *a).returncode == 0
            return sum(call("try", *fault, "cause", "change", "expected") and call(end, "seen") for fault in faults)
        for name, want, got in (
                ("an important place", mends.TRIES, allowed("a", [("body", "knee", "thin")] * 9)),
                ("another place", mends.OTHERS, allowed("b", [("body", "wrist", "crease")] * 9)),
                ("a part", mends.PART, allowed("c", [("body", "knee", str(n)) for n in range(12)])),
                ("two undone in a row", 2, allowed("d", [("body", "knee", "thin")] * 9, "undone")),
                ("a try with spaces round its names", 1, allowed("f", [("body ", " wrist", "crease ")])),
                ("spaces round names", mends.OTHERS, allowed("e", [("body", "wrist", "crease"), ("body ", "wrist", "crease ")] * 3))):
            yield SEEN
            if got != want: yield f"{name}: {got} tries, not {want}"
    if (mends.TRIES, mends.OTHERS, mends.PART) != (4, 2, 8): yield "the limits are not 4, 2 and 8"


def texts():
    slug = lambda title: re.sub(r"[^\w\- ]", "", title.strip().lower()).replace(" ", "-")
    for f in of(".md"):
        for link in re.findall(r"\]\(([^)\s]+)\)", text(f)):
            if re.match(r"\w+:", link): continue
            yield SEEN
            path, _, part = link.partition("#")
            to = os.path.normpath(os.path.join(os.path.dirname(f), path)) if path else f
            if not os.path.exists(to): yield f"{f}: {link} leads nowhere"
            elif part and part not in map(slug, re.findall(r"^#+ (.+)$", text(to), re.M)): yield f"{f}: {link}: no such heading"
    for f in FILES:
        try: found = re.search(r"/(?:Users|home)/\w+|[A-Za-z]:\\+Users\\+\w+", text(f))
        except UnicodeDecodeError: continue
        if found: yield f"{f}: a folder of somebody's machine, {found[0]}"
    if kept := run("git", "ls-files", "characters").stdout.split(): yield f"characters/ is in git: {kept[0]}"


if __name__ == "__main__":
    bad = 0
    for question, check in (("every script can be read", syntax), ("data files are whole", data), ("the mouth tool cuts and sews", mouth), ("teeth, tongue and hollow stay under the skin", behind), ("a skin laid ring by ring is closed and unfolded", laid), ("locks of hair end in one point and lie on the head", locks), ("motions stand as their files say", motions), ("a user's own motions play when named", own), ("bones stand as in the preview, and hair swings", swings), ("joints that follow each other in a long row do so to the last", in_a_row), ("on thick soles the hips go down in a crouch by the leg alone", soled), ("a joint or a spring that is set wrongly is refused", refused), ("a cover goes in and changes nothing else", covered), ("a character's outfits are built apart, and each part once", dressed), ("shapes lose the normals that nobody sees and nothing else, and a spoilt sparse table is refused", unseen), ("skin through cloth is found", comes_through), ("a picture has the light on the right side", tones), ("elbows and knees bend as they can", bends), ("lifted shoulders are what the script makes", lifts), ("tries are counted", tries), ("links lead somewhere, nothing private", texts)):
        seen, faults = 0, []
        try:
            for found in check():
                if found is SEEN: seen += 1
                else: faults.append(found)
        except Exception as e: faults.append(f"{type(e).__name__}: {e}")      # the next question is asked all the same
        if not seen: faults.append("found nothing to look at")
        bad += bool(faults)
        print("FAULT" if faults else "OK", question, *faults, sep="\n  " if faults else " ")
    sys.exit(bad > 0)
