"""Leaves out of a file's shapes the changes of normals that nobody sees. Needs numpy, not Blender."""
import numpy as np

KINDS, WIDE = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}, {"SCALAR": 1, "VEC3": 3}

def kept(table, uses):
    """What is still used of a table, as numbers in the old one. uses: where the file names an entry, (dict, key); they get the new numbers."""
    left = sorted({d[k] for d, k in uses}); new = {i: n for n, i in enumerate(left)}
    for d, k in uses: d[k] = new[d[k]]
    table[:] = [table[i] for i in left]; return left

def shapes(g, rest, unseen):
    """All of them go in a material whose normals nobody sees, elsewhere those of a point that stays where it is together with all its neighbours: what the file has there is rounding. unseen: for each material, whether that is so. Changes g, and gives back its data without what is then unused.
    In one primitive all shapes keep their normals or none: three.js takes the normals themselves for the change where one is missing."""
    data = [rest[v.get("byteOffset", 0):][:v["byteLength"]] for v in g["bufferViews"]]
    def part(at, kind, count, wide=1): return np.frombuffer(data[at["bufferView"]], KINDS[kind], count * wide, at.get("byteOffset", 0)).reshape(count, wide)
    def table(i):
        a = g["accessors"][i]; kind, n, wide = a["componentType"], a["count"], WIDE[a["type"]]; r = part(a, kind, n, wide).copy() if "bufferView" in a else np.zeros((n, wide), KINDS[kind])
        if s := a.get("sparse"): r[part(s["indices"], s["indices"]["componentType"], s["count"])[:, 0]] = part(s["values"], kind, s["count"], wide)
        return r
    def add(values): g["bufferViews"].append({"buffer": 0, "byteLength": values.nbytes}); data.append(values.tobytes()); return {"bufferView": len(data) - 1}
    primitives = [p for m in g["meshes"] for p in m["primitives"]]
    for P in [m["primitives"] for m in g["meshes"] if m["primitives"][0].get("targets")]:
        at = [table(p["attributes"]["POSITION"]) for p in P]; begin = np.cumsum([0, *map(len, at)]); place = np.unique(np.vstack(at), axis=0, return_inverse=True)[1].ravel()      # the file has a point once for each material and edge of the texture: one place is one point
        faces = place[np.vstack([table(p["indices"]).astype(int).reshape(-1, 3) + b for p, b in zip(P, begin)])]
        for shape in zip(*(p["targets"] for p in P)):
            moved = np.zeros(len(place), bool); moved[place[np.vstack([table(T["POSITION"]) for T in shape]).any(1)]] = True
            near = moved.copy(); near[faces[moved[faces].any(1)]] = True
            for p, T, b in zip(P, shape, begin):
                if "material" in p and unseen[p["material"]]: del T["NORMAL"]; continue
                n = table(T["NORMAL"]); n[~near[place[b:b + len(n)]]] = 0; on = np.flatnonzero(n.any(1)).astype("<u2" if len(n) < 65536 else "<u4"); a = {"componentType": 5126, "count": len(n), "type": "VEC3"}; T["NORMAL"] = len(g["accessors"]); g["accessors"].append(a)      # a new one: other shapes may share the old
                if len(on) * (12 + on.itemsize) >= n.nbytes: a.update(add(n))
                elif len(on): a["sparse"] = {"count": len(on), "indices": {**add(on), "componentType": 5125 if on.itemsize == 4 else 5123}, "values": add(n[on])}      # none at all: a table without data is one of zeros
    kept(g["accessors"], [(d, k) for p in primitives for d in (p["attributes"], *p.get("targets", [])) for k in d] + [(p, "indices") for p in primitives] + [(s, "inverseBindMatrices") for s in g.get("skins", [])])
    data = [data[i] for i in kept(g["bufferViews"], [(d, "bufferView") for a in g["accessors"] for d in (a, *(a.get("sparse", {}).get(k, {}) for k in ("indices", "values"))) if "bufferView" in d] + [(i, "bufferView") for i in g.get("images", [])])]
    at = 0
    for i, (v, b) in enumerate(zip(g["bufferViews"], data)): v["byteOffset"] = at; data[i] = b + b"\0" * (-len(b) % 4); at += len(data[i])
    g["buffers"][0]["byteLength"] = at; return b"".join(data)
