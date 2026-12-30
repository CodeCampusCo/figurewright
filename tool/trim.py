"""The skin that clothes cover for good, left out: of the finished file what the maker names, of the file that is given away also what the tool finds."""
import math, re
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

WAYS = [Vector((math.sqrt(1 - z * z) * math.cos(k * 2.39996), math.sqrt(1 - z * z) * math.sin(k * 2.39996), z)) for n in [2000] for k in range(n) for z in [1 - (2 * k + 1) / n]]   # evenly over a sphere

def tree(L):
    P, F = [], []
    for o in L: n = len(P); P += [v.co[:] for v in o.data.vertices]; F += [[n + i for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(P, F)

def spots(P):
    near = KDTree(len(P)); [near.insert(p, i) for i, p in enumerate(P)]; near.balance(); return near

def under(name, skins, clothes, all_, far, low, high, margin):
    """Marks the faces of the skins, between the heights low and high, that have the clothes over each corner, no more than `far` above it, and lie more than `margin` from all skin that has not."""
    over, seen = tree(clothes), tree(all_)
    on = [[over.ray_cast(v.co, v.normal, far)[0] is not None for v in o.data.vertices] for o in skins]; bare = [v.co for o, c in zip(skins, on) for v, x in zip(o.data.vertices, c) if not x]; near = spots(bare); all_faces = left = 0; open_ = []
    for o, c in zip(skins, on):
        deep = [x and low <= v.co.z <= high and (not bare or near.find(v.co)[2] > margin) for v, x in zip(o.data.vertices, c)]; gone = [all(deep[i] for i in p.vertices) for p in o.data.polygons]
        a = o.data.attributes.get("under") or o.data.attributes.new("under", "BOOLEAN", "FACE"); a.data.foreach_set("value", [x or y.value for x, y in zip(gone, a.data)]); left += sum(gone); all_faces += len(gone)
        for i in {i for p, x in zip(o.data.polygons, gone) if x for i in p.vertices}: v = o.data.vertices[i]; ways = [d for d in WAYS[::10] if d.dot(v.normal) > .02]; open_.append(sum(not seen.ray_cast(v.co + v.normal * 1e-4, d)[0] for d in ways) / len(ways))
    print("TRIM", name, "NOTHING left out:" if not left else "EVERYTHING left out:" if left == all_faces else "left out:", left, "of", all_faces, "faces, margin mm", round(1000 * margin, 1), "at rest it could be looked at from", f"{100 * sum(open_) / max(len(open_), 1):.1f} % of all directions, where most from {100 * max(open_, default=0):.0f} %")

def mark(body, skins, clothes, far, margin):
    """Marks the faces of the body with clothes over each corner, no more than `far` above it, that nobody can look at through a collar, a cuff or a hem, with a `margin` round what can be seen: as far as the cloth slides. clothes: only what moves with the skin; what swings or is rigid uncovers it."""
    over, all_ = tree(clothes), tree([*clothes, *skins])
    def covered(v):
        hit = over.ray_cast(v.co, v.normal, far)
        return hit[0] is not None and hit[1].dot(v.normal) < 0 and all(d.dot(v.normal) < .02 or all_.ray_cast(v.co + v.normal * 1e-4, d)[0] for d in WAYS)
    on = [covered(v) for v in body.data.vertices]; bare = [v.co for v, c in zip(body.data.vertices, on) if not c] + [v.co for o in skins if o is not body for v in o.data.vertices if not covered(v)]
    near = spots(bare)
    deep = [c and (not bare or near.find(v.co)[2] > margin) for v, c in zip(body.data.vertices, on)]; gone = [all(deep[i] for i in p.vertices) for p in body.data.polygons]
    body.data.attributes.new("trim", "BOOLEAN", "FACE").data.foreach_set("value", gone); print("TRIM", sum(gone), "of", len(gone), "faces of the body, margin mm", round(1000 * margin, 1), "points that can be seen or lie bare", len(on) - sum(on), "of", len(on))

def cut(o, mark):
    import bmesh
    b = bmesh.new(); b.from_mesh(o.data); k = b.faces.layers.bool[mark]; bmesh.ops.delete(b, geom=[f for f in b.faces if f[k]], context="FACES"); b.to_mesh(o.data); b.free()

def border(o):
    """Marks the points on open edges, on folds sharper than 60 degrees (the hem of a cloth with thickness) and between materials, with their neighbours: the outline tears first where these move."""
    import bmesh
    b = bmesh.new(); b.from_mesh(o.data); on = {v for e in b.edges if len(e.link_faces) != 2 or e.link_faces[0].material_index != e.link_faces[1].material_index or e.calc_face_angle() > math.pi / 3 for v in e.verts}
    on |= {e.other_vert(v) for v in on for e in v.link_edges}; keep = [v in on for v in b.verts]; b.free(); o.data.attributes.new("border", "BOOLEAN", "POINT").data.foreach_set("value", keep)

def bend(arm):
    """One arm up, one down, one leg drawn up, elbows, knees and trunk bent: where cloth folds, a thinned one shows it."""
    import bpy
    for b, axis, deg in (("spine", "Z", 25), ("chest", "X", 15), ("leftUpperArm", "Y", -75), ("rightUpperArm", "Y", -70), ("leftLowerArm", "Z", 80), ("rightLowerArm", "Z", -80), ("leftUpperLeg", "X", 80), ("leftLowerLeg", "X", -90), ("rightLowerLeg", "X", -40), ("leftHand", "Y", 30), ("rightHand", "Y", 30)):
        if p := arm.pose.bones.get(b): at = Matrix.Translation(p.head); p.matrix = at @ Matrix.Rotation(math.radians(deg), 4, axis) @ at.inverted() @ p.matrix; bpy.context.view_layer.update()

def thin(o, far, names, whole, least=500):
    """Fewer faces, piece by piece, as few as leave 99.5 % of the surface within `far` of where it was, at rest, bent and in each expression. Pieces under `least` triangles, creases, nails and buttons, stay whole. So does what `whole` names. Points marked as border stay in place."""
    import bmesh, bpy
    kinds = np.zeros(len(o.data.polygons), int); o.data.attributes["piece"].data.foreach_get("value", kinds)
    if all((kinds == k).sum() < least or whole and re.search(whole, names[k]) for k in np.unique(kinds)): return
    keys = [k.name for k in o.data.shape_keys.key_blocks[1:]] if o.data.shape_keys else []; spot = np.empty(3 * len(o.data.vertices)); o.data.vertices.foreach_get("co", spot)   # expressions go along as an offset at each point, so all lose the same faces
    for i, k in enumerate(keys): to = np.empty_like(spot); o.data.shape_keys.key_blocks[k].data.foreach_get("co", to); o.data.attributes.new(f"shape{i}", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", to - spot)
    if keys: o.shape_key_clear()
    arm = o.parent; bend(arm); at = lambda m: ([v.co.copy() for v in m.vertices], [p.vertices[:] for p in m.polygons])
    def off(a, b):
        d = [T.find_nearest(p)[3] for (P, F), (Q, G) in ((a, b), (b, a)) for T in [BVHTree.FromPolygons(Q, G)] for p in P + [sum((P[i] for i in f), Vector()) / len(f) for f in F]]; return sorted(d)[int(.995 * (len(d) - 1))]
    made = []
    for k in np.unique(kinds):
        c = bpy.data.objects.new(f"{o.name}_{k}", o.data.copy()); bpy.context.collection.objects.link(c); made.append(c)
        b = bmesh.new(); b.from_mesh(c.data); L = b.faces.layers.int["piece"]; bmesh.ops.delete(b, geom=[f for f in b.faces if f[L] != k], context="FACES"); b.to_mesh(c.data); b.free()
        if len(c.data.polygons) < least or whole and re.search(whole, names[k]): continue
        full = c.copy(); full.data = c.data.copy(); bpy.context.collection.objects.link(full); keep = [a.value for a in c.data.attributes["border"].data]
        free = c.vertex_groups.new(name="free"); free.add([i for i, x in enumerate(keep) if not x], 1, "REPLACE"); m = c.modifiers.new("thin", "DECIMATE"); m.vertex_group = "free"; a = c.modifiers.new("arm", "ARMATURE"); a.object = arm
        def looks():
            for on in (False, True): a.show_viewport = on; bpy.context.view_layer.update(); yield at(c.evaluated_get(bpy.context.evaluated_depsgraph_get()).data)
            a.show_viewport = False; bpy.context.view_layer.update(); e = c.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; P, F = at(e)
            for i in range(len(keys)):
                by = [x.vector.copy() for x in e.attributes[f"shape{i}"].data]
                if any(x.length_squared for x in by): yield [p + x for p, x in zip(P, by)], F
        m.show_viewport = False; was = list(looks()); m.show_viewport = True; lo, hi = .01, 1.0
        for _ in range(7):
            m.ratio = (lo * hi) ** .5; lo, hi = (lo, m.ratio) if all(off(x, y) <= far for x, y in zip(was, looks())) else (m.ratio, hi)
        m.ratio = hi; c.modifiers.remove(a); t = c.modifiers.new("normals", "DATA_TRANSFER"); t.object = full; t.use_loop_data = True; t.data_types_loops = {"CUSTOM_NORMAL"}; t.loop_mapping = "POLYINTERP_NEAREST"
        e = c.evaluated_get(bpy.context.evaluated_depsgraph_get()); new = bpy.data.meshes.new_from_object(e, preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get()); c.modifiers.clear(); c.data = new; c.vertex_groups.remove(c.vertex_groups["free"])
        there = KDTree(len(new.vertices)); [there.insert(v.co, i) for i, v in enumerate(new.vertices)]; there.balance(); gap = max((there.find(p)[2] for p, x in zip(was[0][0], keep) if x), default=0)
        print("THIN", names[k], len(was[0][1]), "->", len(new.polygons), "border points", sum(keep), "moved by mm", round(1000 * gap, 3)); bpy.data.objects.remove(full)
    name = o.data.name; o.data = made[0].data; bpy.ops.object.select_all(action="DESELECT")
    for c in made[1:]: c.select_set(True)
    bpy.data.objects.remove(made[0]); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.join() if len(made) > 1 else None
    if keys: o.shape_key_add(name="Basis", from_mix=False)
    for i, k in enumerate(keys):
        to = np.empty(3 * len(o.data.vertices)); by = np.empty_like(to); o.data.vertices.foreach_get("co", to); o.data.attributes[f"shape{i}"].data.foreach_get("vector", by); o.shape_key_add(name=k, from_mix=False).data.foreach_set("co", to + by)
    for p in arm.pose.bones: p.matrix_basis.identity()
    if name in bpy.data.meshes: bpy.data.meshes[name].name += "_full"
    o.data.name = name
