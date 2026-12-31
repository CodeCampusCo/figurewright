"""Shapes from numbers read off drawings. Space: x to the picture's right, d towards the viewer, v down, in the sheet's pixels."""
import numpy as np
try: import bpy, bmesh
except ModuleNotFoundError: pass      # outside Blender all but Model and fuse can be used

def curve(xs, ys):
    """Monotone cubic through the points: no overshoot between them."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float); h = np.diff(xs); s = np.diff(ys) / h; m = np.zeros_like(ys)
    for i in range(1, len(xs) - 1):
        if s[i-1] * s[i] > 0:
            a, b = 2 * h[i] + h[i-1], h[i] + 2 * h[i-1]; m[i] = (a + b) / (a / s[i-1] + b / s[i])
    m[0], m[-1] = s[0], s[-1]
    def f(x):
        x = np.clip(np.asarray(x, float), xs[0], xs[-1]); i = np.clip(np.searchsorted(xs, x, "right") - 1, 0, len(h) - 1); t = (x - xs[i]) / h[i]
        return ys[i] * (1+2*t) * (1-t)**2 + h[i] * m[i] * t * (1-t)**2 + ys[i+1] * t*t * (3-2*t) + h[i] * m[i+1] * t*t * (t-1)
    return f

def path(points, n):
    """n points evenly along a smooth line through the given ones (any number of columns)."""
    p = np.asarray(points, float); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]; a, b, c, e = q[i-1:i+3]
        out.append(.5 * (2*b + (c-a)*t + (2*a-5*b+4*c-e)*t**2 + (3*b-a-3*c+e)*t**3))
    r = np.vstack(out + [p[-1:]]); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(r, axis=0), axis=1))]
    return np.column_stack([np.interp(np.linspace(0, l[-1], n), l, r[:, k]) for k in range(r.shape[1])])

class Shell:
    """A closed form given row by row: half width, front depth, back depth, depth of the widest place, squareness."""
    def __init__(self, rows, squareness=2.0, bumps=None):
        r = np.asarray(rows, float); self.w, self.f, self.b, self.c = (curve(r[:, 0], r[:, i]) for i in (1, 2, 3, 4))
        self.p = squareness if callable(squareness) else (lambda v: squareness); self.bumps = bumps
    def at(self, angle, v, k=1.0):
        """angle in degrees: 0 front, 90 the picture's right, 180 back."""
        a = np.radians(angle); s, w, c = np.sin(a), self.w(v), self.c(v); q = np.maximum(1 - np.abs(s) ** self.p(v), 0) ** (1 / self.p(v))
        d = c + np.where(np.cos(a) >= 0, self.f(v) - c, self.b(v) - c) * q; x = w * s
        if self.bumps: d = d + np.where(np.cos(a) >= 0, self.bumps(x, v), 0)
        return np.stack(np.broadcast_arrays(x * k, c + (d - c) * k, v), -1)
    def on(self, x, v, lift=0.0, back=False):
        """The place seen at (x, v) in the front (or back) picture, raised by lift along the surface's normal."""
        x, v = np.broadcast_arrays(np.asarray(x, float), np.asarray(v, float))
        def g(x, v):
            a = np.degrees(np.arcsin(np.clip(x / np.maximum(self.w(v), 1e-6), -.999, .999))); return self.at(180 - a if back else a, v)[..., 1]
        d = g(x, v); e = .5; n = np.stack([-(g(x+e, v) - g(x-e, v)) / (2*e), np.ones_like(d), -(g(x, v+e) - g(x, v-e)) / (2*e)], -1)
        if back: n = -n
        return np.stack([x, d, v], -1) + lift * n / np.linalg.norm(n, axis=-1, keepdims=True)

def quads(rows, cols, wrap=False, start=0):
    c = cols if wrap else cols - 1
    return [(start + i*cols + j, start + i*cols + (j+1) % cols, start + (i+1)*cols + (j+1) % cols, start + (i+1)*cols + j) for i in range(rows - 1) for j in range(c)]

class Piece:
    """Points, faces and each face's material; pieces add up."""
    def __init__(self, points=None, faces=(), material=None):
        self.p = np.zeros((0, 3)) if points is None else np.asarray(points, float).reshape(-1, 3); self.f = list(faces); self.m = [material] * len(self.f) if not isinstance(material, list) else material
    def __add__(self, o):
        r = Piece(np.vstack([self.p, o.p])); n = len(self.p); r.f = self.f + [tuple(i + n for i in q) for q in o.f]; r.m = self.m + o.m; return r

def between(surface, xs, top, bottom, lift, material, rows=8, clip=None):
    """A flat shape lying on a surface between two edges, raised by lift (one number, or one for each row); clip = (upper, lower) hides what is outside, by folding it onto the edge."""
    xs = np.asarray(xs, float); t = np.linspace(0, 1, rows)[:, None]; v = (1 - t) * top(xs) + t * bottom(xs)
    if clip: v = np.clip(v, clip[0](xs), np.maximum(clip[0](xs), clip[1](xs)))
    return Piece(surface.on(np.broadcast_to(xs, v.shape), v, np.reshape(lift, (-1, 1, 1)) if np.ndim(lift) else lift), quads(rows, len(xs)), material)

def disc(surface, cx, cy, rx, ry, lift, material, clip, limit=None, n=25):
    """An ellipse on the surface, cut by the opening it is seen through and, if given, by limit = (upper, lower)."""
    xs = cx + rx * np.sin(np.linspace(-np.pi/2, np.pi/2, n)); h = ry * np.sqrt(np.maximum(1 - ((xs - cx) / rx) ** 2, 0)); up, low = cy - h, cy + h
    if limit: up, low = np.clip(up, *limit), np.clip(low, *limit)
    return between(surface, xs, lambda x: up, lambda x: low, lift, material, 17, clip)

def stroke(surface, points, lift, material, n=24, m=3):
    """A drawn line: points (x, v, half width)."""
    p = path(points, n); t = np.gradient(p[:, :2], axis=0); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9); side = np.column_stack([-t[:, 1], t[:, 0]]); w = np.maximum(p[:, 2:3], 0)
    s = np.linspace(-1, 1, m); xy = p[:, None, :2] + side[:, None] * w[:, None] * s[None, :, None]
    return Piece(surface.on(xy[..., 0], xy[..., 1], lift), quads(n, m), material)

def pointed(rings, material, root=()):
    """Closed rings of points, one after the other, the last drawn together to one point."""
    n, c = np.shape(rings)[:2]; tip = (n - 1) * c
    return Piece(np.vstack([np.reshape(rings[:-1], (-1, 3)), np.mean(rings[-1], 0)]), quads(n - 1, c, True) + [(tip - c + j, tip - c + (j + 1) % c, tip) for j in range(c)] + list(root), material)

def lock(points, width, thick, material, facing=None, root=.1, tip=3.0, gloss=None, n=36, m=11):
    """A lock of hair along points (x, d, v): a lens across, tapered to its tip. gloss = (material, v, height, [places across])."""
    c = path(points, n); t = np.linspace(0, 1, n); taper = np.minimum(1, root + (1 - root) * t / .3) ** .6 * (1 - t ** tip) ** .8; w = width * taper; s = np.linspace(-1, 1, m)
    out = facing if facing is not None else None
    def place(i, s, raise_):
        raise_ = raise_ - 9 * max(0, 1 - t[i] / .22) ** 2   # the root sinks into the hair below it
        x, d, v = c[i]; r = max(np.hypot(x, d), 40)
        if out is None:
            a = s * w[i] / r; e = np.array([x, d]) / np.hypot(x, d); g = np.array([e[0]*np.cos(a) + e[1]*np.sin(a), e[1]*np.cos(a) - e[0]*np.sin(a)]); q = g * (np.hypot(x, d) + raise_)
        else:
            g = np.array(out, float) / np.hypot(*out); q = np.array([x, d]) + np.array([g[1], -g[0]]) * s * w[i] + g * (raise_ - 2.5 * s * s)
        return (q[0], q[1], v)
    high = lambda i, s: thick * (1 - abs(s) ** 2.2) * min(1, taper[i] * 1.3)
    ring = [[place(i, a, high(i, a)) for a in s] + [place(i, a, -.4 * high(i, a)) for a in s[-2:0:-1]] for i in range(n)]
    ring[-1] = [tuple(c[-1])] * len(ring[0])
    piece = pointed(ring, material)
    if gloss:
        mat, at, tall, places = gloss
        for j, a in enumerate(places):
            mid = at + tall * .28 * (-1) ** j; size = tall * (.55 + .45 * ((j * 7) % 5) / 4); pts = []
            for q in np.linspace(-1, 1, 7):
                i = int(np.argmin(abs(c[:, 2] - (mid + q * size / 2)) + 1000 * (np.arange(n) > n * .7))); f = np.interp(mid + q * size / 2, c[:int(n*.7), 2], np.arange(int(n*.7)))
                lo, hi = int(f), min(int(f) + 1, n - 1); z = f - lo; hw = .08 * (1 - q * q) ** .8 * min(1, 26 / width)
                for side in (-1, 1): b = a + side * hw; pts.append((1 - z) * np.array(place(lo, b, high(lo, b) + .9)) + z * np.array(place(hi, b, high(hi, b) + .9)))
            piece = piece + Piece(np.array(pts), quads(7, 2), mat)
    return piece

def tress(left, right, material, deep=5, start=75, thick=15, fine=(), gloss=None, shade=(), n=30, m=17):
    """One lock of a carved mass: a closed solid between two edges (x, d, v) that meet at its tip. Neighbours share an edge down to where they part,
    and the groove between them is cut deep pixels into the surface, growing from the height start. fine: places across for shallower cuts."""
    L, R = path(left, n), path(right, n); pol = lambda p: (np.unwrap(np.arctan2(p[:, 0], p[:, 1])), np.hypot(p[:, 0], p[:, 1])); (aL, rL), (aR, rR) = pol(L), pol(R)
    turn = np.round((aR - aL).mean() / (2 * np.pi)) * 2 * np.pi; aR = aR - turn; t = np.linspace(0, 1, n); s = np.linspace(-1, 1, m); end = np.sqrt(np.clip((1 - t) / .16, 0, 1))
    def surface(i, q, lift=0.0):
        """i: row, may be fractional; q: -1..1 across."""
        f = lambda a: np.interp(i, np.arange(n), a); w = (q + 1) / 2; a, r, v = (1-w) * f(aL) + w * f(aR), (1-w) * f(rL) + w * f(rR), (1-w) * f(L[:, 2]) + w * f(R[:, 2]); e = f(end)
        g = deep * np.clip((v - start) / 110, 0, 1) ** .7 * e; r = r - g * abs(q) ** 5 - sum(.45 * g * np.clip((f(t) - .3) / .3, 0, 1) * np.exp(-((q - c) / .1) ** 2) for c in fine) + lift
        return np.array([np.sin(a) * r, np.cos(a) * r, v])
    ring = [[surface(i, q) for q in s] + [surface(i, q, -thick * end[i] - .4) for q in s[::-1]] for i in range(n)]
    piece = pointed(ring, material, [tuple(range(2 * m))[::-1]])
    art = Piece()   # shine and shade lie on the solid and are kept apart from it
    for at, tall, q, wide in gloss or ():
        mid = (L[:, 2] + R[:, 2]) / 2; top = np.argmax(mid > at - 40) if (mid > at - 40).any() else 0; row = lambda v: np.interp(v, mid[:int(n * .8)], np.arange(int(n * .8))); pts = []
        for z in np.linspace(-1, 1, 9):
            for side in (-1, 1): pts.append(surface(row(at + z * tall / 2), q + side * wide * (1 - abs(z)) ** .8, .9))
        art = art + Piece(np.array(pts), quads(9, 2), "hair_gloss")
    for q, top, low, wide in shade:   # the dark of a cut: a wedge from the height top, widest near low
        mid = (L[:, 2] + R[:, 2]) / 2; row = lambda v: np.interp(v, mid, np.arange(n)); pts = []
        for z in np.linspace(0, 1, 15):
            for side in (0, 1): pts.append(surface(row(top + z * (low - top)), q - np.sign(q) * side * wide * np.sin(np.pi * z ** 1.6) ** .8, .7))
        art = art + Piece(np.array(pts), quads(15, 2), "hair_inner")
    piece.art = art
    return piece

class Model:
    def __init__(self, scale, top_v, height, colours, expressions):
        """scale: metres in one pixel; top_v sits at height metres. colours: name -> (light, shade) in 0..255."""
        bpy.ops.wm.read_factory_settings(use_empty=True); self.world = lambda p: np.column_stack([p[:, 0], -p[:, 1], top_v - p[:, 2]]) * scale + [0, 0, height]
        self.expressions = expressions; self.materials = {}; lin = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
        for k, (light, shade) in colours.items():
            m = self.materials[k] = bpy.data.materials.new(k); m.use_nodes = True; l = [c / 255 for c in light]
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = [lin(c) for c in l] + [1]; m["light"] = l; m["shade"] = [min(1, b / a) for a, b in zip(light, shade)]
    def add(self, name, make, closed=False, sheet=False):
        """make(state) -> Piece. The neutral state gives the shape; every expression that changes it gives a shape key.
        closed: a solid; sheet: an open form with an inside, all wound one way; otherwise each face looks away from the head."""
        if getattr(make, "art", None) is not None and make.art.f: self.add(name + "_Art", make.art)
        def whole(p, state=""):   # the exporter writes nan as 0, and a shape with one is lost
            if not np.isfinite(p).all(): raise ValueError(f"{name} {state}: {(~np.isfinite(p).all(1)).sum()} of {len(p)} points have no place (nan): was a Surface read beside its outline?")
            return p
        base = make({}) if callable(make) else make; p = whole(self.world(base.p)); mesh = bpy.data.meshes.new(name); faces = base.f
        if not closed:   # face away from the head's axis
            q = np.array([p[[*f[:3], f[-1]]] for f in faces]); n = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); o = q.mean(1) * [1, 1, 0]; o[:, 2] = 1e-4
            votes = (n * o).sum(1); votes = np.full(len(votes), votes.sum()) if sheet else votes; faces = [f if s >= 0 else f[::-1] for f, s in zip(faces, votes)]
        mesh.from_pydata(p.tolist(), [], faces); names = list(dict.fromkeys(base.m)); [mesh.materials.append(self.materials[k]) for k in names]
        mesh.polygons.foreach_set("material_index", [names.index(k) for k in base.m]); mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
        if closed:
            b = bmesh.new(); b.from_mesh(mesh); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(mesh); b.free()
        o = bpy.data.objects.new(name, mesh); bpy.context.collection.objects.link(o)
        if callable(make):
            for k, state in self.expressions.items():
                q = whole(self.world(make(state).p), k)
                if abs(q - p).max() > 1e-6:
                    if not o.data.shape_keys: o.shape_key_add(name="Basis")
                    o.shape_key_add(name=k).data.foreach_set("co", q.ravel())
        return o
    def save(self, path): bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_extras=True, export_morph=True, export_morph_normal=True)

def fuse(model, cube, under, wide, even=None):
    """One closed skin over everything made so far, named Body: fused in small cubes (metres), the joins rounded, then as few faces as the form needs.
    under: the heights between which the trunk, out to wide from the middle, wears the plain underlayer; cut into the faces, so that its edge runs straight.
    even: size of the final faces in metres, all alike; without it the mesh is thinned, which can leave slivers that show as stray outline marks."""
    bpy.ops.object.select_all(action="DESELECT"); body = bpy.data.objects["Body"]
    for o in bpy.data.objects:
        if o.type == "MESH": o.select_set(True)
    bpy.context.view_layer.objects.active = body; bpy.ops.object.join()
    for kind, s in (("REMESH", {"mode": "VOXEL", "voxel_size": cube, "use_smooth_shade": True}), ("SMOOTH", {"factor": .5, "iterations": 14}), ("REMESH", {"mode": "VOXEL", "voxel_size": even, "use_smooth_shade": True}) if even else ("DECIMATE", {"ratio": .14, "use_symmetry": True, "symmetry_axis": "X"}), *([("SMOOTH", {"factor": .5, "iterations": 6})] if even else [])):
        m = body.modifiers.new(kind, kind)
        for a_, v in s.items(): setattr(m, a_, v)
        bpy.ops.object.modifier_apply(modifier=m.name)
    b = bmesh.new(); b.from_mesh(body.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=.0003); bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=.0003)   # thinning can leave a pinched edge: open it and close the hole
    for _ in range(5):
        bad = [e for e in b.edges if len(e.link_faces) != 2]
        if not bad: break
        bmesh.ops.delete(b, geom=list({v for e in bad for v in e.verts}), context="VERTS"); bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary]); bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
    b.normal_update()   # thinning can also fold a sliver over: take out the corner that makes it
    fold = [f for f in b.faces if f.calc_area() < 5e-6 and any(e.calc_face_angle(0) > 2.5 for e in f.edges)]
    bmesh.ops.dissolve_verts(b, verts=list({max(f.loops, key=lambda l: l.calc_angle()).vert for f in fold})); bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 3])
    for z in under: bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], dist=(even or 0) * .25 or 1e-5, plane_co=(0, 0, z), plane_no=(0, 0, 1))
    bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 3]); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(body.data); b.free()
    body.data.materials.append(model.materials["underlayer"])
    for p in body.data.polygons: p.material_index = int(under[0] < p.center.z < under[1] and abs(p.center.x) < wide)
