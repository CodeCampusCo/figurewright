"""Does skin show through the clothes, in any test motion, from any side? Without a browser.

    python3 check/through.py model.vrm out.png [caught] [lifted] [motion ...]

All motions but the lifted ones, or those named; with lifted, the lifted ones of these. Those that travel are left out unless named or caught: held, they have the poses of those on the spot. At eight moments from sixteen sides. Prints how much skin came through, in pixels of 1/330 of the figure's height, and the worst places, and pictures the two worst moments of each motion, that skin in red. Every moment is held until skirts and hair hang as in the preview; with caught, they are in the middle of the swing.
Skin is what has a material named skin... or underlayer..., but for the head's; clothes are the rest of the mesh Clothes. Covered is skin that clothes hide at rest from every side, however far off they hang; nobody looks from straight above or below, so what only shows from there, under a skirt, counts as covered. It is through where the clothes' outer side lies inside the body behind it, and so is all covered skin before their outer side that hangs together with such a place. So skin seen under a hem or up a sleeve does not count, unless the cloth beside it sinks into the body. Skin with no cloth behind it does not count either: another side shows that. One garment through another does not show here.
It works on half of the processors; PROCESSES=n takes n. Needs numpy, and node for what swings."""
import concurrent.futures, multiprocessing, os, re, sys
import numpy as np
import look, pose
from look import draw

YAWS, PITCHES, TIMES = range(0, 360, 45), (-15, 25), 8
FINE = 330      # pixels to the figure's height
RIM = .055      # metres on a figure whose head joint is 1.335 m up, scaled to others: how far clothes may slide at a collar, a cuff or a hem; chosen
RED = [225, 0, 0]


class Dressed(look.Vrm):
    def __init__(self, file):
        super().__init__(file)
        names = [(self.g["nodes"][i]["name"], self.g["materials"][p["material"]]["name"]) for i, p in self.parts]
        self.skin = [bool(re.match("skin|underlayer", m)) and not re.match("Head|Face", n) for n, m in names]
        self.cloth = [n.startswith("Clothes") and not re.match("skin|underlayer", m) for n, m in names]
        self.faces = [self.table(p["indices"])[:, 0].astype(int).reshape(-1, 3) for _, p in self.parts]
        rest = [self.table(p["attributes"]["POSITION"]) * [1, -1, -1] for _, p in self.parts]
        self.tall = np.ptp(np.vstack(rest)[:, 1]) - self.lift
        self.at_rest(rest, [self.table(p["attributes"]["NORMAL"]) * [1, -1, -1] for _, p in self.parts])

    def view(self, points, yaw, pitch):
        """Every part's points in pixels, how many pixels the picture is wide, and its middle."""
        low, high = np.min([p.min(0) for p in points], 0), np.max([p.max(0) for p in points], 0)
        k, w, centre = FINE / self.tall, int(np.linalg.norm(high - low) * FINE / self.tall) + 4, (low + high) / 2
        M = draw.axes(yaw, pitch).T * [k, k, 1]
        return [(p - centre) @ M + [w / 2, w / 2, 0] for p in points], w, centre

    def at_rest(self, rest, normals):
        """covered: which triangles of the skin clothes hide from every side, and all skin near them. outer: which triangles of the clothes are seen from outside, and not from under a hem, with the other clothes taken away. A piece of clothes wound inside out is turned. way: 1 or -1, by how each triangle is wound."""
        seen = [np.zeros((2, len(p)), bool) for p in rest]      # with the normals as they are, and turned
        facing = np.zeros((len(rest), 2), int)      # of the foremost points of each piece, seen level, how many face the viewer and how many face away; from above, the far wall's inner side would count
        for yaw in YAWS:
            for pitch in (*PITCHES, 0):
                flat, w, _ = self.view(rest, yaw, pitch)
                best = np.full(w * w, draw.NOTHING, "f")
                alone = {}
                for k in np.flatnonzero(self.cloth):
                    alone[k] = np.full(w * w, draw.NOTHING, "f")
                    draw.cover(flat[k], self.faces[k], w, alone[k], np.empty(w * w, int), 0)
                    np.maximum(best, alone[k], out=best)
                for k, p in enumerate(flat):
                    if not (self.skin[k] or self.cloth[k] and pitch >= 0): continue
                    x, y = np.rint(p[:, :2]).astype(int).T
                    at, to = y * w + x, normals[k] @ draw.axes(yaw, pitch)[2]
                    if self.skin[k]: seen[k][0] |= (to > .3) & (best[at] < p[:, 2])
                    else:
                        for i, side in enumerate((to, -to)):
                            seen[k][i] |= (side > .3) & (alone[k][at] < p[:, 2] + .003)
                            if pitch == 0: facing[k, i] += ((side > .8) & (best[at] < p[:, 2] + .0005)).sum()      # so steep that an inner wall, 2.5 mm behind, is not taken for the foremost
        turned = facing[:, 1] > facing[:, 0]
        seen, normals = [s[int(t)] for s, t in zip(seen, turned)], [-n if t else n for n, t in zip(normals, turned)]
        rim = RIM * (self.worlds()[self.g["extensions"]["VRMC_vrm"]["humanoid"]["humanBones"]["head"]["node"]][1, 3] - self.lift) / 1.335
        bare = np.vstack([p[s] for p, s, skin in zip(rest, seen, self.skin) if skin])
        self.covered = [(~s & ~near(p, bare, rim))[f].all(1) if skin else np.zeros(len(f), bool) for p, s, f, skin in zip(rest, seen, self.faces, self.skin)]
        self.outer = [s[f].any(1) for s, f in zip(seen, self.faces)]
        self.way = [np.sign(np.einsum("ij,ij->i", np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]), n[f].sum(1))) for p, n, f in zip(rest, normals, self.faces)]

    def stand(self, stood):
        """The points of every part, the figure standing so."""
        out = []
        for i, p in self.parts:
            h = self.held(i, p, stood)
            out.append((np.einsum("pij,pj->pi", h[:, :3, :3], self.table(p["attributes"]["POSITION"])) + h[:, :3, 3]) * [1, -1, -1])
        return out

    def through(self, points, yaw, pitch):
        """The pixels that show skin through the clothes, how many pixels the picture is wide, and its middle."""
        flat, w, centre = self.view(points, yaw, pitch)
        def towards(k, f, way):      # which triangles turn the side to the viewer that they turn outwards
            a, b, c = (flat[k][f[:, j], :2] for j in range(3))
            return ((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])) * way < 0
        def beside(k, at, nearest=np.inf, furthest=-np.inf):      # which triangles can meet these pixels between these nearnesses
            x, y, p = at % w, at // w, flat[k]
            out = sum(v.astype("u1") << i for i, v in enumerate((p[:, 0] < x.min(), p[:, 0] > x.max(), p[:, 1] < y.min(), p[:, 1] > y.max(), p[:, 2] < furthest, p[:, 2] > nearest)))
            a, b, c = self.faces[k].T
            return out[a] & out[b] & out[c] == 0
        empty = lambda: np.full(w * w, draw.NOTHING, "f")
        best, owner, none = empty(), np.zeros(w * w, int), np.zeros(0, int)
        for k in np.flatnonzero([c.any() for c in self.covered]):
            f = self.faces[k][self.covered[k]]
            draw.cover(flat[k], f[towards(k, f, self.way[k][self.covered[k]])], w, best, owner, 1)
        for some in (self.cloth, [not c for c in self.cloth]):      # clothes hide most of it; only then come skin and hair
            for k in np.flatnonzero(some):
                at = np.flatnonzero(owner > 0)
                if not len(at): return none, w, centre
                f = self.faces[k][beside(k, at, furthest=best[at].min()) & ~self.covered[k]]
                draw.cover(flat[k], f, w, best, owner, -len(f))
        at = np.flatnonzero(owner > 0)
        if not len(at): return none, w, centre
        front, behind, left, inner = empty(), empty(), empty(), np.zeros(w * w, int)      # left: where the line of sight leaves the body again
        front[at] = best[at]
        for k in np.flatnonzero(np.logical_or(self.cloth, self.skin)):
            some = beside(k, at, nearest=best[at].max())
            f, way = self.faces[k][some], self.way[k][some]
            if self.skin[k]: draw.cover(flat[k], f[~towards(k, f, way)], w, left, inner.copy(), 0, front)
            else:
                shows = self.outer[k][some] & towards(k, f, way)
                for g, first in ((f[~shows], -len(f)), (f[shows], 1)): draw.cover(flat[k], g, w, behind, inner, first, front)
        outside = np.zeros(w * w, bool)
        outside[at] = inner[at] > 0      # before the clothes' outer side
        found = new = at[outside[at] & (behind > left)[at] & (left > draw.NOTHING)[at]]      # there the clothes lie inside the body
        outside[found] = False
        while len(new):
            new = np.unique(np.concatenate([new - 1, new + 1, new - w, new + w]))
            new = new[outside[new]]
            outside[new] = False
            found = np.concatenate([found, new])
        return found, w, centre


def near(points, others, far):
    """Which points lie within far of one of the others."""
    cells, mine, out = {}, {}, np.zeros(len(points), bool)
    for table, of in ((cells, others), (mine, points)):
        for i, c in enumerate(map(tuple, np.floor(of / far).astype(int))): table.setdefault(c, []).append(i)
    for (x, y, z), i in mine.items():
        close = [k for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) for k in cells.get((x + a, y + b, z + c), [])]
        if close: out[i] = (((points[i][:, None] - others[close]) ** 2).sum(2) < far * far).any(1)
    return out


def shot(vrm, stood, yaw, pitch, wide=420):
    """The figure from there, what came through in red."""
    points = vrm.stand(stood)
    at, w, centre = vrm.through(points, yaw, pitch)
    p = draw.picture(vrm.face({}, yaw, pitch, stood), yaw, pitch, centre, w * vrm.tall / FINE, w, 2, outwards=True)[0]
    p.reshape(-1, 3)[at] = RED
    out, k = np.full((wide, wide, 3), 255.), min(w, wide)
    a, b = (w - k) // 2, (wide - k) // 2
    out[b:b + k, b:b + k] = p[a:a + k, a:a + k]
    return out


def begin(vrm):
    global VRM
    VRM = vrm


def look_at(stood):
    points = VRM.stand(stood)
    return {(yaw, pitch): len(VRM.through(points, yaw, pitch)[0]) for yaw in YAWS for pitch in PITCHES}


def main():
    if len(sys.argv) < 3: sys.exit(__doc__)
    file, out, *ids = sys.argv[1:]
    if caught := "caught" in ids: ids.remove("caught")
    if "lifted" in ids: ids = [id + "-lifted" for id in ids if id != "lifted"] or [id for id, m in pose.motions().items() if "of" in m and (caught or "travel" not in m)]
    for id in ids: pose.known(id)
    vrm = Dressed(file)
    covered, skin = sum(c.sum() for c in vrm.covered), sum(len(c) for c, s in zip(vrm.covered, vrm.skin) if s)
    if not covered: sys.exit("FAILED: no skin counts as covered, so nothing was looked at")
    asked = [(id, round(float(whole * (k + .5) / TIMES), 2)) for id in ids or [id for id, m in pose.motions().items() if "of" not in m and (caught or "travel" not in m)] for whole in [sum(long for _, long in pose.clips(id))] for k in range(TIMES)]
    swung = pose.swung(file, [{"motion": id, "t": t, "caught": caught} for id, t in asked])
    if swung is None and vrm.g["extensions"].get("VRMC_springBone", {}).get("springs"): sys.exit("FAILED: a skirt that hangs stiff lets legs through that it would not, so nothing was counted")
    if swung is None: swung = [pose.stand(vrm, *pose.moment(id, t)) for id, t in asked]
    found, by = [], {}
    with concurrent.futures.ProcessPoolExecutor(int(os.environ.get("PROCESSES", 0)) or max((os.cpu_count() or 2) // 2, 1), multiprocessing.get_context("spawn"), initializer=begin, initargs=(vrm,)) as pool:
        for i, ((id, t), sides) in enumerate(zip(asked, pool.map(look_at, swung))):
            found += [(n, id, t, yaw, pitch, i) for (yaw, pitch), n in sides.items() if n]
            by[id] = by.get(id, 0) + sum(sides.values())
            if i % TIMES == TIMES - 1: print(f"{id}: {by[id]}", flush=True)
    found.sort(key=lambda f: -f[0])
    print(f"THROUGH {sum(by.values())} pixels in {len(found)} of {len(asked) * len(YAWS) * len(PITCHES)} pictures; {covered} of {skin} triangles of skin are covered")
    for n, id, t, yaw, pitch, _ in found[:12]: print(f"  {id} {t} s, yaw {yaw}, pitch {pitch}: {n} px")
    worst, moments = [], set()
    for f in found:
        if f[5] not in moments and sum(asked[m][0] == f[1] for m in moments) < 2:
            moments.add(f[5])
            worst.append(f)
    if not worst: return
    draw.LIGHT = np.array([-.12, -.35, .93])
    shots = [shot(vrm, swung[i], yaw, pitch) for *_, yaw, pitch, i in worst]
    shots += [np.full_like(shots[0], 255.)] * (-len(shots) % 6)
    draw.save(np.vstack([np.hstack(shots[i:i + 6]) for i in range(0, len(shots), 6)]), out)
    print(f"{out}: the two worst moments of each motion, what came through in red; row by row: " + " | ".join(f"{id} {t} s at {yaw}" for _, id, t, yaw, *_ in worst))


if __name__ == "__main__":
    try: main()
    except (pose.Unread, KeyError) as e: sys.exit(f"{sys.argv[1]} cannot be read here: {f'no {e}' if isinstance(e, KeyError) else e}")
