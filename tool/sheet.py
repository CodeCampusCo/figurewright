"""Turns landmarks on the drawings into measures. python3 tool/sheet.py <character> prints them and says where the views disagree.
characters/<character>/sheet.json: {"height": metres, "views": {"front": {"image": file in sheets/, "box": [x0, y0, x1, y1], "points": {name: [x, y]}}, "side": {..., "faces": "left" or "right"}, ...}}
"worn", optional: {an edge's name: metres of clothing drawn over it}, taken off so that the clothes find room later.
Points are pixels of the image from its top left. In the front view limbs are marked on the character's left, the picture's right."""
import json, math, os, sys

FRONT = ["top", "chin", "neck", "shoulder", "elbow", "wrist", "fingertips", "waist", "hip", "knee", "ankle", "floor", "middle"]   # middle: any place on the line that halves the figure
SIDE = ["top", "chin", "neck", "shoulder", "waist", "hip", "knee", "ankle", "floor", "middle"]   # middle: any place on the upright through the hip joint
DEPTH = ["neck", "shoulder", "hip", "knee", "ankle"]   # joints whose place in the side view gives their depth; the other marks there check heights
# where the body's surface lies, each optional: the dummy guesses what is not marked
FRONT_EDGE = ["head edge", "chest edge", "waist edge", "hip edge", "upper arm edge", "forearm edge", "thigh edge", "calf edge", "foot edge"]
SIDE_EDGE = ["head front", "head back", "chest front", "chest back", "waist front", "waist back", "hip front", "hip back", "toe", "heel"]
OFF = 0.01   # views that differ by more than this share of the height are reported
# joints of the fingers from the wrist, in shares of the hand's length: outwards, back, up
HAND = {"Index": [(.506, -.141, .002), (.686, -.163, -.014), (.806, -.173, -.05)], "Middle": [(.526, -.048, .006), (.725, -.051, -.015), (.854, -.051, -.062)], "Ring": [(.502, .047, .002), (.682, .063, -.023), (.803, .071, -.074)],
        "Little": [(.458, .135, -.005), (.596, .164, -.029), (.687, .178, -.074)], "Thumb": [(.171, -.119, -.024), (.287, -.239, -.062), (.418, -.338, -.113)]}

def scale(view, height): return height / (view["points"]["floor"][1] - view["points"]["top"][1])
def up(view, height, name): return (view["points"]["floor"][1] - view["points"][name][1]) * scale(view, height)

def measure(folder):
    """The joints in metres, standing in a T-pose: x to the character's left, y to its back, z up."""
    S = json.load(open(os.path.join(folder, "sheet.json"))); H, F, side = S["height"], S["views"]["front"], S["views"].get("side"); P = F["points"]
    missing = [n for n in FRONT if n not in P]
    if missing: raise SystemExit("front view lacks: " + ", ".join(missing))
    s = scale(F, H)
    out = {n: [abs(P[n][0] - P["middle"][0]) * s, 0.0, up(F, H, n)] for n in FRONT}
    for n, p in (side or {}).get("points", {}).items():   # depth, where the side view has the same landmark
        if n in DEPTH and "middle" in side["points"]: out[n][1] = (p[0] - side["points"]["middle"][0]) * scale(side, H) * (1 if side["faces"] == "left" else -1)
    far = lambda a, b: math.dist([P[a][0] * s, P[a][1] * s], [P[b][0] * s, P[b][1] * s])
    for a, b in (("shoulder", "elbow"), ("elbow", "wrist"), ("wrist", "fingertips")): out[b] = [out[a][0] + far(a, b), out["shoulder"][1], out["shoulder"][2]]   # drawn hanging or in an A: only the lengths count
    for n in ("top", "chin", "neck", "waist"): out[n][0] = 0.0
    size = {}; line = {"upper arm edge": ("shoulder", "elbow"), "forearm edge": ("elbow", "wrist"), "thigh edge": ("hip", "knee"), "calf edge": ("knee", "ankle")}
    for n in FRONT_EDGE:   # half a width: from the middle line, from the ankle, or from the line through a limb's joints
        if n not in P: continue
        x, y = P[n]
        if n in line: (ax, ay), (bx, by) = (P[j] for j in line[n]); size[n] = abs((bx - ax) * (ay - y) - (ax - x) * (by - ay)) / math.dist((ax, ay), (bx, by)) * s
        else: size[n] = abs(x - P["ankle" if n == "foot edge" else "middle"][0]) * s
    if side and "middle" in side["points"]:   # places from front to back, the back positive
        for n in SIDE_EDGE:
            if n in side["points"]: size[n] = (side["points"][n][0] - side["points"]["middle"][0]) * scale(side, H) * (1 if side["faces"] == "left" else -1)
    for n, thick in S.get("worn", {}).items():   # the drawing shows the clothes' outline: the body lies this far inside it
        if n in size: size[n] -= math.copysign(min(thick, abs(size[n]) * .6), size[n])
    return {"height": H, "size": size, "at": out}

def bones(m):
    """The bones a character starts with; one that needs other places writes its own "bones" in parts.json."""
    a = m["at"]; mix = lambda p, q, t: [u + (v - u) * t for u, v in zip(p, q)]; middle = lambda p: [0, p[1], p[2]]; hip = a["hip"]; hips = [0, hip[1], hip[2] + (a["waist"][2] - hip[2]) * .27]
    B = {"hips": [None, hips], "spine": ["hips", mix(hips, a["waist"], .9)], "chest": ["spine", mix(a["waist"], a["neck"], .32)], "neck": ["chest", a["neck"]], "head": ["neck", mix(a["chin"], a["top"], .09)],
         "leftShoulder": ["chest", [a["shoulder"][0] * .23, a["shoulder"][1], a["shoulder"][2]]], "leftUpperArm": ["leftShoulder", a["shoulder"]], "leftLowerArm": ["leftUpperArm", a["elbow"]], "leftHand": ["leftLowerArm", a["wrist"]],
         "leftUpperLeg": ["hips", hip], "leftLowerLeg": ["leftUpperLeg", a["knee"]], "leftFoot": ["leftLowerLeg", a["ankle"]]}
    B["head"][1][1] = B["neck"][1][1] = a["neck"][1]; long = a["fingertips"][0] - a["wrist"][0]
    for finger, joints in HAND.items():
        last = "leftHand"
        for part, (x, y, z) in zip(("Metacarpal", "Proximal", "Distal") if finger == "Thumb" else ("Proximal", "Intermediate", "Distal"), joints): name = f"left{finger}{part}"; B[name] = [last, [a["wrist"][0] + x * long, a["wrist"][1] + y * long, a["wrist"][2] + z * long]]; last = name
    return B

def faults(folder):
    """What the drawings disagree about, or what is out of order."""
    S = json.load(open(os.path.join(folder, "sheet.json"))); H, V = S["height"], S["views"]; out = []
    P = V["front"]["points"]; order = ["top", "chin", "neck", "waist", "hip", "knee", "ankle", "floor"]
    out += [f"front: {b} is not below {a}" for a, b in zip(order, order[1:]) if P[b][1] <= P[a][1]]
    if P["shoulder"][0] <= P["middle"][0]: out.append("front: mark the limbs at the picture's right")
    for name, v in V.items():
        if name == "front" or not {"top", "floor"} <= set(v.get("points", {})): continue
        for n in set(v["points"]) & set(order[1:-1]):
            d = up(v, H, n) - up(V["front"], H, n)
            if abs(d) > OFF * H: out.append(f"{n} sits {abs(d) * 100:.1f} cm {'higher' if d > 0 else 'lower'} in the {name} view than in the front view")
    return out

if __name__ == "__main__":
    folder = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "characters", sys.argv[1]); m = measure(folder)
    print("metres: x to its left, y to its back, z up"); [print(f"  {n:<15}{p[0]:7.3f}{p[1]:7.3f}{p[2]:7.3f}") for n, p in m["at"].items() if n not in ("middle", "floor")]; [print(f"  {n:<15}{v:7.3f}") for n, v in m["size"].items()]
    print("\n".join("CHECK " + f for f in faults(folder)) or "the views agree")
