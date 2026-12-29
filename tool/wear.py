"""Clothes: cut as simple closed forms, fused, opened, and dropped on the body; the shape they rest in is kept."""
import os, sys
from collections import Counter
from kit import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree

caps = lambda n, m: quads(n, m, True) + [tuple(range(m)), tuple(range((n - 1) * m, n * m))]
def loft(W, rows, material, n=70, m=64, power=2.25):
    """A trunk: rows of (height, half width, front, back), metres."""
    z, w, f, b = path(rows, n).T; a = np.linspace(0, 2 * np.pi, m + 1)[:-1][None]; e = lambda t: np.sign(t) * abs(t) ** (2 / power)
    return Piece(W(w[:, None] * e(np.sin(a)), ((f + b) / 2)[:, None] + ((f - b) / 2)[:, None] * e(np.cos(a)), z[:, None] + 0 * a).reshape(-1, 3), caps(n, m), material)
def sleeve(W, side, rows, material, n=60, m=40):
    """Along a T-posed arm: rows of (x, height, forward, half height, half depth)."""
    x, z, f, h, d = path(rows, n).T; a = np.linspace(0, 2 * np.pi, m + 1)[:-1][None]
    return Piece(W(side * (x[:, None] + 0 * a), f[:, None] + d[:, None] * np.cos(a), z[:, None] + h[:, None] * np.sin(a)).reshape(-1, 3), caps(n, m), material)
def leg(W, side, rows, material, n=80, m=40, turn=0, ankle=(.13, -.024)):
    """Down a leg and along a foot: rows of (front point forward, its height, back point forward, its height, middle x, half width outwards, inwards). turn: degrees the foot points out below the ankle (height, forward)."""
    ff, fz, bf, bz, cx, wo, wi = path(rows, n).T; a = np.linspace(0, 2 * np.pi, m + 1)[:-1][None]; c, s = np.cos(a), np.sin(a); mid = lambda p, q: ((p + q) / 2)[:, None] + c * ((p - q) / 2)[:, None]; u, z = mid(ff, bf), mid(fz, bz)
    t = np.clip((ankle[0] - z) / .05, 0, 1); x = cx[:, None] + s * np.where(s > 0, wo[:, None], wi[:, None]) + (u - ankle[1]) * np.tan(np.radians(turn)) * t * t * (3 - 2 * t)
    return Piece(W(side * x, u, z).reshape(-1, 3), caps(n, m), material)

points = lambda o: np.array([v.co[:] for v in o.data.vertices])
tree = lambda o: BVHTree.FromPolygons([v.co[:] for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons])
def put(o, p): o.data.vertices.foreach_set("co", np.asarray(p, float).ravel()); o.data.update()
def load(path):
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path); return [o for o in bpy.data.objects if o not in old and o.type == "MESH"]
def apply(o, kind, **s):
    bpy.context.view_layer.objects.active = o; m = o.modifiers.new("m", kind)
    for k, v in s.items(): setattr(m, k, v)
    bpy.ops.object.modifier_apply(modifier="m")
def swing(p, rest, shoulder, down, back=False):
    """Lowers the arms about the shoulders (x, y, z), or raises them again; how much a point follows depends on its place at rest."""
    ease = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1)); sx, _, sz = shoulder; w = ease((abs(rest[:, 0]) - sx + .035) / .07) * np.maximum(ease((rest[:, 2] - sz + .11) / .05), ease((abs(rest[:, 0]) - sx - .03) / .04) * ease((rest[:, 2] - sz + .20) / .05)); S = np.where(rest[:, 0] > 0, 1, -1)
    co, si = np.cos(np.radians(down)), np.sin(np.radians(down)); A = np.zeros((len(p), 2, 2)); A[:, 0, 0] = A[:, 1, 1] = 1 - w + w * co; A[:, 0, 1] = w * si * S; A[:, 1, 0] = -w * si * S
    c = np.column_stack([sx * S, 0 * w + sz]); q = p.copy(); v = (p[:, [0, 2]] - c)[..., None]; q[:, [0, 2]] = c + (np.linalg.solve(A, v) if back else A @ v)[..., 0]; return q
def inside(t, p, what):
    d = np.array([(q - Vector(v)).length if (Vector(v) - q).dot(n) < 0 else 0 for v in p for q, n, _, _ in [t.find_nearest(v)]]); bad = p[d > .0005]
    print("INSIDE", what, len(bad), "deepest mm", round(1000 * d.max(), 1), "about", bad[np.argsort(-d[d > .0005])[:4]].round(3).tolist())

def drape(model, name, pieces, material, body, planes, pinned, hole=None, shoulder=None, down=45, cube=.009, rounds=25, frames=50, wall=.0025, mass=.15, stretch=15, bend=40):
    """Makes the garment `name` out of overlapping closed pieces and lets it fall on the body (a .glb of one mesh).
    planes: (point, normal), cuts it open there, away from the normal; hole(p): what else is cut away. pinned(points): what holds it: waist, neck, cuffs. shoulder: with sleeves, the joint they are lowered about while falling.
    World metres: x to its left, y to its back, z up."""
    C = bpy.context; made = [model.add(f"{name}_{i}", p, closed=True) for i, p in enumerate(pieces)]; bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in made]
    o = C.view_layer.objects.active = made[0]; bpy.ops.object.join(); o.name = name; apply(o, "REMESH", mode="VOXEL", voxel_size=cube); apply(o, "SMOOTH", iterations=10)
    b = bmesh.new(); b.from_mesh(o.data)
    for co, no in planes: bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], dist=cube * .1, plane_co=co, plane_no=no, clear_outer=True)
    if hole: bmesh.ops.delete(b, geom=[f for f in b.faces if hole(f.calc_center_median())], context="FACES")
    for _ in range(12):   # even every cut along itself
        edge = {v: [e.other_vert(v).co.copy() for e in v.link_edges if e.is_boundary] for v in b.verts if v.is_boundary}
        for v, near in edge.items(): v.co = v.co * .5 + sum(near, Vector()) / len(near) * .5
    b.to_mesh(o.data); b.free(); body = load(body)[0]; rest, t = points(o), tree(body); inside(t, rest, name + " as cut")
    for i, v in enumerate(rest):
        q, n, _, _ = t.find_nearest(v)
        if (Vector(v) - q).dot(n) < .004: rest[i] = q + n * .004
    lower = (lambda p, r, back=False: swing(p, r, shoulder, down, back)) if shoulder else lambda p, r, back=False: p
    B0 = points(body); put(o, lower(rest, rest)); put(body, lower(B0, B0)); pin = pinned(rest); o.vertex_groups.new(name="pin").add(np.flatnonzero(pin).tolist(), 1, "REPLACE")
    body.modifiers.new("c", "COLLISION"); body.collision.thickness_outer = .003; body.collision.cloth_friction = 12
    cl = o.modifiers.new("cloth", "CLOTH"); st, cs = cl.settings, cl.collision_settings
    for k, v in dict(vertex_group_mass="pin", quality=8, air_damping=2, bending_model="ANGULAR", mass=mass, tension_stiffness=stretch, compression_stiffness=stretch, shear_stiffness=stretch / 3, bending_stiffness=bend).items(): setattr(st, k, v)
    for k, v in dict(use_collision=True, distance_min=.003, collision_quality=4, use_self_collision=True, self_distance_min=.002).items(): setattr(cs, k, v)
    C.scene.frame_start = cl.point_cache.frame_start = 1; C.scene.frame_end = cl.point_cache.frame_end = frames
    for f in range(1, frames + 1): C.scene.frame_set(f)
    now = np.array([v.co[:] for v in o.evaluated_get(C.evaluated_depsgraph_get()).data.vertices]); o.modifiers.clear(); inside(tree(body), now, name + " at rest"); now = lower(now, rest, True); put(body, B0)
    # even out what is smaller than a fold: every small dent draws a stray outline
    E = np.array([e.vertices[:] for e in o.data.edges]); deg = np.bincount(E.ravel(), minlength=len(now))[:, None]; rim = {v for e, c in Counter(k for p in o.data.polygons for k in p.edge_keys).items() if c == 1 for v in e}; held = pin | np.isin(np.arange(len(now)), list(rim))
    for k in range(2 * rounds):
        m = np.zeros_like(now); np.add.at(m, E[:, 0], now[E[:, 1]]); np.add.at(m, E[:, 1], now[E[:, 0]]); step = (m / deg - now) * (.5 if k % 2 == 0 else -.52); step[held] = 0; now = now + step
    for i, v in enumerate(now):   # a point caught inside comes back out
        q, n, _, _ = t.find_nearest(v)
        if (Vector(v) - q).dot(n) < .002: now[i] = q + n * .002
    put(o, now); inside(t, now, name + " arms out"); print("DRAPE", name, len(now), "points, fell mm", round(1000 * np.linalg.norm(now - rest, axis=1).max()))
    bpy.data.objects.remove(body); apply(o, "SOLIDIFY", thickness=wall, offset=1); o.data.materials.clear(); o.data.materials.append(model.materials[material]); o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons)); return o
def creases(model, W, name, on, lines, material, lift=.0014):
    """Folds as the drawing has them: tapered strokes laid on the finished garment `on`. lines: (view, width, points); the points are what the drawing shows from that view, metres: front, back (x, height), left, right (forward, height), top (x, forward)."""
    t = tree(on); ray = {"front": lambda u, v: ((u, -2, v), (0, 1, 0)), "back": lambda u, v: ((u, 2, v), (0, -1, 0)), "left": lambda u, v: ((2, -u, v), (-1, 0, 0)), "right": lambda u, v: ((-2, -u, v), (1, 0, 0)), "top": lambda u, v: ((u, -v, 3), (0, 0, -1))}
    for i, (view, width, pts) in enumerate(lines):
        hit = [t.ray_cast(*map(Vector, ray[view](*p))) for p in (path(pts, 24) if len(pts) > 2 else np.linspace(*pts, 24))]; hit = [h for h in hit if h[0]]
        if len(hit) < 8: print("CREASE off the cloth:", name, i); continue
        p, n = (np.array([h[k][:] for h in hit]) for k in (0, 1)); d = np.gradient(p, axis=0); s = np.cross(n, d); s /= np.linalg.norm(s, axis=1, keepdims=True); w = width / 2 * np.sin(np.linspace(.12, np.pi - .04, len(p)))[:, None] ** .8
        q = np.stack([p + s * w * a + n * h for a, h in ((1, lift * .6), (.6, lift), (-.6, lift), (-1, lift * .6), (0, -.0004))], 1).reshape(-1, 3)
        model.add(f"{name}_{i}", Piece(W(q[:, 0], -q[:, 1], q[:, 2]), caps(len(p), 5), material), closed=True)
def soften(o, material, rows, cols):
    """Makes the patch `o`, a grid of rows by cols points, fade from its middle to nothing at its rim: one picture instead of many steps. material: its own, used nowhere else."""
    n = 64; y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1; a = np.clip(1 - np.hypot(x, y), 0, 1); a = a * a * (3 - 2 * a); c = np.array(material["light"]); px = np.dstack([np.broadcast_to(c, (n, n, 3)), a * .8]).astype(np.float32)
    nodes, links = material.node_tree.nodes, material.node_tree.links; tex = nodes.get("fade")
    if not tex:
        im = bpy.data.images.new(material.name, n, n, alpha=True); im.pixels.foreach_set(px.ravel()); im.pack(); tex = nodes.new("ShaderNodeTexImage"); tex.name = "fade"; tex.image = im; b = nodes["Principled BSDF"]; links.new(tex.outputs["Color"], b.inputs["Base Color"]); links.new(tex.outputs["Alpha"], b.inputs["Alpha"])
    uv = o.data.uv_layers.new(name="UVMap"); [setattr(uv.data[l.index], "uv", (l.vertex_index % cols / (cols - 1), l.vertex_index // cols / (rows - 1))) for l in o.data.loops]
