"""A plain figure from the landmarks alone, to judge proportions in motion before anything is sculpted. blender -b --python dummy.py -- <character>/out/dummy.glb"""
import bpy, bmesh, os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, sheet
from kit import Model, Piece, quads

out = sys.argv[sys.argv.index("--") + 1]; m = sheet.measure(os.path.dirname(os.path.dirname(os.path.abspath(out)))); A = {k: np.array(v) for k, v in m["at"].items()}; size = m["size"]
M = Model(1, 0, 0, {"skin": ((255, 227, 204), (231, 178, 164)), "underlayer": ((190, 194, 202), (152, 156, 168))}, {}); U = sheet.bones(m)["head"][1][2] / 1.335
def tube(rows, across, n=32):
    """Rings of (centre, half size along across[0], half size along across[1])."""
    a = np.linspace(0, 2 * np.pi, n + 1)[:-1, None]; e1, e2 = map(np.array, across); p = np.vstack([np.array(c) + np.cos(a) * r * e1 + np.sin(a) * s * e2 for c, r, s in rows])
    return Piece(np.column_stack([p[:, 0], -p[:, 1], -p[:, 2]]), quads(len(rows), n, True) + [tuple(range(n)), tuple(range((len(rows) - 1) * n, len(rows) * n))], "skin")
def ball(centre, half, n=17): t = np.linspace(.04, np.pi - .04, n); return tube([(np.array(centre) + [0, 0, half[2] * np.cos(k)], half[0] * np.sin(k), half[1] * np.sin(k)) for k in t], ((1, 0, 0), (0, 1, 0)))
flat = ((1, 0, 0), (0, 1, 0)); at = lambda p, dy=0, dz=0: np.array([0, p[1] + dy * U, p[2] + dz * U]); s = A["shoulder"][0]; hip, neck, waist = A["hip"], A["neck"], A["waist"]
def deep(part, front, back):
    """Middle and half of a depth, as marked in the side view or else guessed."""
    f, b = size.get(part + " front", front * U), size.get(part + " back", back * U); return (f + b) / 2, (b - f) / 2
def ring(z, wide, part, front, back, k=1): c, half = deep(part, front, back); return (np.array([0, c, z]), wide, half * k)
chest_w, waist_w, hip_w = size.get("chest edge", .9 * s), size.get("waist edge", .76 * s), size.get("hip edge", 1.03 * s); neck_r = .045 * U if "head edge" not in size else .55 * size["head edge"]
chest = lambda z, k=1: ring(z, chest_w * k, "chest", -.085, .085, k); up = neck[2] - waist[2]
M.add("Body", tube([(at(neck, 0, .013), neck_r, neck_r * .85), chest(neck[2] - .12 * up, .78), chest(neck[2] - .28 * up), chest(waist[2] + .45 * up), ring(waist[2], waist_w, "waist", -.072, .072), ring(hip[2] + .06 * U, hip_w * .98, "hip", -.082, .098), ring(hip[2] - .02 * U, hip_w, "hip", -.078, .1), ring(hip[2] - .08 * U, hip_w * .55, "hip", -.078, .1, .45)], flat), closed=True)
M.add("Neck_", tube([(at(neck, 0, -.03), neck_r, neck_r), ((A["chin"] + A["top"]) / 2 * [0, 0, 1] + [0, neck[1], 0], neck_r * .9, neck_r * .9)], flat), closed=True)
arm_r, fore_r, thigh_r, calf_r = (size.get(n + " edge", d * U) for n, d in (("upper arm", .036), ("forearm", .030), ("thigh", .058), ("calf", .043)))
toe, heel = size.get("toe", A["ankle"][1] - .15 * U), size.get("heel", A["ankle"][1] + .045 * U); foot_w = size.get("foot edge", .034 * U)
for k in (1, -1):
    side = lambda p: np.array(p) * [k, 1, 1]; arm = [(A["shoulder"] - [1.1 * arm_r, 0, 0], arm_r * 1.1), (A["shoulder"], arm_r * 1.15), ((A["shoulder"] + A["elbow"]) / 2, arm_r), (A["elbow"], (arm_r + fore_r) / 2 * .92), ((A["elbow"] * .7 + A["wrist"] * .3), fore_r), (A["wrist"], fore_r * .72)]
    M.add(f"Arm{k}", tube([(side(p), r, r) for p, r in arm], ((0, 1, 0), (0, 0, 1))), closed=True)
    knee, ankle = A["knee"], A["ankle"]; leg = [(hip + [0, .01 * U, .02 * U], thigh_r), (hip * .7 + knee * .3, thigh_r * 1.03), (hip * .25 + knee * .75, thigh_r * .8), (knee, (thigh_r + calf_r) / 2 * .8), (knee * .7 + ankle * .3 + [0, .015 * U, 0], calf_r), (ankle, calf_r * .6)]
    M.add(f"Leg{k}", tube([(side(p), r, r) for p, r in leg], flat), closed=True)
    h = ankle[2]; foot = [(0, .55, .65), (.13, 1.0, .88), (.48, .7, 1), (.8, .4, 1.05), (1, .22, .6)]   # along the sole from the heel, height, half width
    M.add(f"Foot{k}", tube([(side([ankle[0], heel + (toe - heel) * y, h * z / 2]), w * foot_w, h * z / 2) for y, z, w in foot], ((1, 0, 0), (0, 0, 1))), closed=True)
bpy.ops.object.select_all(action="SELECT"); body = bpy.data.objects["Body"]; bpy.context.view_layer.objects.active = body; bpy.ops.object.join()
for kind, set_ in (("REMESH", {"mode": "VOXEL", "voxel_size": .005 * U, "use_smooth_shade": True}), ("SMOOTH", {"factor": .5, "iterations": 10})):
    x = body.modifiers.new(kind, kind); [setattr(x, a, v) for a, v in set_.items()]; bpy.ops.object.modifier_apply(modifier=kind)
low, high = hip[2] - .1 * U, min(neck[2] - .11 * U, A["shoulder"][2] - 1.15 * arm_r - .01 * U); b = bmesh.new(); b.from_mesh(body.data)
for z in (low, high): bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], dist=1e-5, plane_co=(0, 0, z), plane_no=(0, 0, 1))
b.to_mesh(body.data); b.free(); body.data.materials.clear(); [body.data.materials.append(M.materials[k]) for k in ("skin", "underlayer")]
for p in body.data.polygons: p.material_index = int(low < p.center.z < high)
tall = A["top"][2] - A["chin"][2]; M.add("Head", ball([0, (size.get("head front", neck[1] - .37 * tall) + size.get("head back", neck[1] + .37 * tall)) / 2, (A["top"][2] + A["chin"][2]) / 2], (size.get("head edge", .32 * tall), (size.get("head back", neck[1] + .37 * tall) - size.get("head front", neck[1] - .37 * tall)) / 2, tall / 2)), closed=True)
half = (A["fingertips"][0] - A["wrist"][0]) / 2
for k, n in ((1, "L"), (-1, "R")): M.add(f"Hand_{n}", ball([k * (A["wrist"][0] + half * .95), A["wrist"][1], A["wrist"][2]], (half * 1.05, half * .48, half * .2)), closed=True)
M.save(out)
