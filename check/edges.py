"""Open edges and wrongly wound faces in the skin of a finished VRM file: python3 check/edges.py model.vrm ...
Points are one when they lie together both at rest and in aa, if the file has it, so that shut lips are not taken for one edge. A bald head without a body has two open loops: the neck, and the lips (the hollow behind them is a part of its own); each ear laid on it has its own, and so has a groove for the nose's line (tool/groove.py): its floor is of another colour."""
import sys
import numpy as np
import look


def skin(v, names=("skin", "skin_fold")):
    points, faces, count = [], [], 0
    for i, p in v.parts:
        if v.g["materials"][p["material"]]["name"] not in names: continue
        a = v.table(p["attributes"]["POSITION"])
        b = a + sum(v.table(p["targets"][m["index"]]["POSITION"]) * m["weight"] for m in v.expressions.get("aa", {}).get("morphTargetBinds", []) if m["node"] == i)
        points.append(np.hstack([a, b])); faces.append(v.table(p["indices"])[:, 0].astype(int).reshape(-1, 3) + count); count += len(a)
    points = np.vstack(points)
    _, first, one = np.unique(np.round(points, 6), axis=0, return_index=True, return_inverse=True)
    t = one.ravel()[np.vstack(faces)]
    return points[first], t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]


def report(points, t):
    e = np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    pair, times = np.unique(np.sort(e, 1), axis=0, return_counts=True)
    way, same = np.unique(e, axis=0, return_counts=True)
    group = {}
    def top(a):
        while group.setdefault(a, a) != a: a = group[a]
        return a
    for a, b in pair[times == 1].tolist(): group[top(a)] = top(b)
    loops = {}
    for a in list(group): loops.setdefault(top(a), []).append(a)
    box = lambda q: "x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f" % tuple(np.stack([q.min(0), q.max(0)], 1).ravel())
    for k in sorted(loops.values(), key=len, reverse=True): print(f"  loop of {len(k)}: {box(points[k][:, :3])}")
    print(f"  loops {len(loops)}, edges of three faces {(times > 2).sum()}, wound against the neighbour {(same > 1).sum()}")
    for a, b in way[same > 1]: print("    at", points[[a, b], :3].mean(0).round(4))


if __name__ == "__main__":
    for file in sys.argv[1:]: print(file); report(*skin(look.Vrm(file)))
