"""Both hands, palm down, pointing out along x; the right one mirrors the left. blender -b --factory-startup --python hands.py -- <character>/out/hands.glb
The character's base.py may size them: HAND = {"wrist": place, "palm", "width", "thick", "finger", "round", "thumb"}, the last six as shares of a slim grown-up's hand; where the finger joints then are goes to out/hands.json.
For a forearm that ends on the palm point for point: out/hands-ring.json, the left palm's first two rings, as in "Ring files" of the runbook.
Inside, a place is (u, f, h): along the hand from the wrist joint, forward (the thumb's side), up; metres."""
import bpy, json, os, sys; OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1]); sys.path.insert(0, os.path.dirname(os.path.dirname(OUT)))
from base import *
size_ = {"wrist": (.57, -.01, 1.215), "palm": 1, "width": 1, "thick": 1, "finger": 1, "round": 1, "thumb": 1, **globals().get("HAND", {})}; X0, F0, Z0 = size_["wrist"]; PALM, WIDE, THICK, LONG, ROUND, THUMB = (size_[k] for k in ("palm", "width", "thick", "finger", "round", "thumb"))

def solid(rings, material="skin"):
    """A closed tube through rings of (u, f, h) places."""
    r = np.asarray(rings); n, c = r.shape[:2]
    return Piece(W(X0 + r[..., 0], F0 + r[..., 1], Z0 + r[..., 2]), quads(n, c, True) + [tuple(range(c)), tuple(range((n - 1) * c, n * c))], material)
bell = lambda x, at, wide: np.exp(-((x - at) / wide) ** 2)

# --- palm: u, half width, middle (forward), top, bottom
P = np.array([(-.035, .0240, 0, .0190, .0190), (-.022, .0232, 0, .0176, .0178), (-.006, .0222, 0, .0152, .0156), (.004, .0232, .0005, .0146, .0158), (.018, .0282, .0016, .0142, .0162),
    (.035, .0338, .0018, .0136, .0150), (.055, .0364, .0012, .0126, .0126), (.072, .0368, .0004, .0119, .0112), (.083, .0364, .0004, .0114, .0108), (.090, .0344, .0006, .0102, .0100), (.0945, .0306, .001, .0078, .0080), (.0968, .0256, .0012, .0038, .0044)])
width, middle, top, bottom = (curve(P[:, 0], P[:, i]) for i in (1, 2, 3, 4))
def palm():
    us = np.r_[np.linspace(-.035, .072, 20), np.linspace(.077, .0968, 7)]; th = np.linspace(0, 2 * np.pi, 29)[:-1]; co, si = np.cos(th), np.sin(th); p = 2 / 2.3; rings = []
    for u in us:
        f = middle(u) + width(u) * np.sign(co) * abs(co) ** p; s = np.sign(si) * abs(si) ** p; h = np.where(si >= 0, top(u), bottom(u)) * s; under = np.maximum(-si, 0) ** .6
        h = h + under * (.0050 * bell(u, .052, .022) * bell(co, -.05, .5)           # hollow of the palm
                         - .0082 * bell(u, .030, .024) * bell(co, .62, .36)         # base of the thumb
                         - .0030 * bell(u, .035, .028) * bell(co, -.70, .28)        # the heel under the little finger
                         - .0016 * bell(u, .078, .008))                             # pads under the knuckles
        back = np.maximum(si, 0) * np.clip((u - .03) / .05, 0, 1)
        h = h + back * sum(.0011 * bell(u, .083, .010) * bell(f, at, .0050) for at in (.0245, .0083, -.0082, -.0237))   # knuckles
        slant = np.clip((u - .055) / .035, 0, 1) * np.interp(f, [-.037, -.024, -.008, .009, .025, .037], [-.015, -.011, -.004, 0, -.002, -.005])
        rings.append(np.column_stack([u + slant, f, h]))
    return solid(np.array(rings) * [PALM, WIDE, THICK])

def digit(start, lengths, sunk, yaws, pitches, radius, roll=0, sides=12, step=.0052):
    """A finger from its knuckle (start), three bones long, its root sunk behind. yaws / pitches: each bone's heading, degrees: forward / down.
    Returns the solid and the nail lying on it."""
    thumb = roll != 0; start = np.array(start) * [PALM, WIDE, THICK]; lengths = np.array(lengths) * (THUMB if thumb else LONG); sunk *= PALM; radius = np.array(radius) * ROUND
    joints = np.cumsum(lengths); L = joints[-1]; r0, r1 = radius
    s = np.r_[np.arange(-sunk, L - r1, step), L - r1 * np.array([1, .72, .46, .24, .09, .015])]; s = np.unique(s.round(6))
    mids = np.r_[0, joints[:-1]]; ease = lambda x: np.clip(x / .012 + .5, 0, 1) ** 2 * (3 - 2 * np.clip(x / .012 + .5, 0, 1))
    def turned(x, a): return a[0] + sum((a[i] - a[i-1]) * ease(x - mids[i]) for i in (1, 2))
    def centre(x):   # walk along the bones from the knuckle
        t = np.linspace(0, x, 60); y, q = np.radians(turned(t, yaws)), np.radians(turned(t, pitches))
        d = np.column_stack([np.cos(q) * np.cos(y), np.cos(q) * np.sin(y), -np.sin(q)]); return np.array(start) + d[:-1].sum(0) * x / 59
    def size(x):
        r = np.interp(x, [-sunk, 0, .5 * mids[1], mids[1], .5 * (mids[1] + mids[2]), mids[2], L - .012, L], [r0 * .74, r0 * .99, r0 * .91, r0 * .96, (r0 * .84 + r1 * .16), r0 * .5 + r1 * .5, r1, r1 * .9])
        left = L - x
        return r * np.sqrt(np.clip(1 - (1 - np.clip(left / r1, 0, 1)) ** 2, .02, 1))
    def ring(x, a, lift=0.0):
        y = np.radians(turned(x, yaws)); q = np.radians(turned(x, pitches)); T = np.array([np.cos(q) * np.cos(y), np.cos(q) * np.sin(y), -np.sin(q)])
        B = np.array([-np.sin(y), np.cos(y), 0]); N = np.cross(T, B); R = np.radians(roll); B, N = np.cos(R) * B - np.sin(R) * N, np.cos(R) * N + np.sin(R) * B
        r = size(x) + lift; flat = np.where(np.sin(a) > 0, .90, .96)
        return centre(x) + r * (np.cos(a)[..., None] * B + (np.sin(a) * flat)[..., None] * N)
    th = np.linspace(0, 2 * np.pi, sides + 1)[:-1]; body = solid([ring(x, th) for x in s])
    t = np.linspace(-1, 1, 7); rows = []   # the nail: a thin closed leaf on the last bone's back
    for k in t:
        x = L - .0075 + .0062 * k; half = .72 * np.sqrt(max(1 - .8 * k * k, 0)); a = np.pi / 2 + half * np.linspace(-1, 1, 5)
        rows.append(np.vstack([ring(x, a, .0006), ring(x, a[::-1], .0001)]))
    return body, solid(rows, "blush"), [centre(x) for x in mids]

#        knuckle (u, f, h)        bones               sunk  heading             bend          thick at root, tip
DIGITS = {"Index": digit((.0885, .0246, .0004), (.032, .022, .019), .022, (7, 5, 4), (5, 17, 27), (.0087, .0058)),
          "Middle": digit((.0920, .0084, .0010), (.035, .024, .020), .024, (1, 0, 0), (6, 20, 31), (.0088, .0059)),
          "Ring": digit((.0878, -.0082, .0004), (.032, .023, .019), .022, (-5, -4, -3), (8, 23, 35), (.0084, .0056)),
          "Little": digit((.0802, -.0236, -.0008), (.025, .018, .017), .020, (-12, -9, -8), (10, 26, 39), (.0075, .0050)),
          "Thumb": digit((.0300, .0208, -.0042), (.030, .030, .025), .020, (46, 37, 27), (13, 17, 22), (.0124, .0063), roll=-42, sides=14)}

hand = palm()
for side, k in (("L", 1), ("R", -1)):
    def put(name, p):
        q = Piece(p.p * [k, 1, 1], p.f, p.m); M.add(name, q, closed=True)
    put(f"Hand_{side}", hand)
    for n, (body, nail, _) in DIGITS.items(): put(f"Finger_{side}_{n}", body); put(f"Finger_{side}_{n}_Art", nail)
M.save(OUT)
if "HAND" in globals():
    names = lambda n: ("Metacarpal", "Proximal", "Distal") if n == "Thumb" else ("Proximal", "Intermediate", "Distal")
    json.dump({f"left{n}{part}": [f"left{n}{names(n)[i - 1]}" if i else "leftHand", [X0 + q[0], -F0 - q[1], Z0 + q[2]]] for n, d in DIGITS.items() for i, (part, q) in enumerate(zip(names(n), d[2]))}, open(OUT[:-4] + ".json", "w"))
at = M.world(hand.p[:56]).reshape(2, 28, 3)[:, np.r_[21:28, :21]]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=OUT); skin = bpy.data.objects["Hand_L"].data.vertices; co = np.array([v.co for v in skin])      # read back: the file rounds the normals, and the neighbour has to have the same
rings = [[skin[int(np.abs(co - p).sum(1).argmin())] for p in ring] for ring in at]
json.dump({"order": "from below over the thumb's side and the back of the hand", "rings": [{"points": [v.co[:] for v in ring], "normals": [v.normal[:] for v in ring]} for ring in rings]}, open(OUT[:-4] + "-ring.json", "w"))
