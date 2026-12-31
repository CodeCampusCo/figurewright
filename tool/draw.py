"""Pictures of a mesh without Blender or a browser: flat light, two tones, no perspective. Also reads and writes PNG. Needs numpy only.

Units are the caller's own, for instance the pixels of a drawing: x to the picture's right, y down, z away from the viewer of the front.
yaw 0 is the front, 90 shows the side with the face to the picture's left; pitch tips the view."""
import struct, zlib
import numpy as np

LIGHT = np.array([-.31, -.8, .51])      # where the light comes from, as seen in the picture: right, down, towards the viewer
NOTHING = -1e6      # nearness where no face is
PIXELS = 4_000_000      # how many covered pixels are worked on at a time: bounds the memory


def normals(points, triangles):
    """The normal of each point: the mean of its faces', larger faces counting more."""
    a, b, c = (points[triangles[:, k]] for k in range(3))
    faces = np.cross(b - a, c - a)
    n = np.stack([np.bincount(triangles.T.ravel(), np.tile(faces[:, k], 3), len(points)) for k in range(3)], 1)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def folded(states, faces, wide):
    """Which faces turn over when the skin is grown outwards by wide, as a player's outline is, in any of the states: they would show as dark flecks, so give them a skin without outline.
    states: the points in each expression; faces: of three or four corners. The limit, a grown face keeping less than .15 of its size in its own direction, was chosen by eye on two heads."""
    of = np.array([i for i, f in enumerate(faces) for _ in range(len(f) - 2)])
    t = np.array([(f[0], f[k], f[k + 1]) for f in faces for k in range(1, len(f) - 1)])
    across = lambda p: np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    bad = np.zeros(len(faces), bool)
    for p in states:
        n = normals(p, t)
        if np.einsum("ij,ij->i", n, p - p.mean(0)).mean() < 0: n = -n      # faces wound the other way
        a = across(p)
        bad[of[(across(p + n * wide) * a).sum(1) < .15 * (a * a).sum(1)]] = True
    return bad


def axes(yaw, pitch=0):
    """The picture's right, down and towards the viewer, in the mesh's axes. Degrees."""
    a, b = np.radians([yaw, pitch])
    right, down, near = np.array([np.cos(a), 0, np.sin(a)]), np.array([0, 1., 0]), np.array([np.sin(a), 0, -np.cos(a)])
    return np.array([right, down * np.cos(b) + near * np.sin(b), near * np.cos(b) - down * np.sin(b)])


def spread(counts):
    """For counts [2, 3]: which item each entry belongs to [0, 0, 1, 1, 1] and its place there [0, 1, 0, 1, 2]."""
    item = np.repeat(np.arange(len(counts)), counts)
    return item, np.arange(len(item)) - np.repeat(np.cumsum(counts) - counts, counts)


def cover(p, triangles, size, best, owner, first, behind=None):
    """Puts the triangles into best (nearness per pixel) and owner (number of the nearest triangle, counted from first). p: right, down, near in pixels. behind: a nearness per pixel; only what is further off counts."""
    a, b, c = (p[triangles[:, k]] for k in range(3))
    area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    top = np.maximum(np.ceil(np.minimum(np.minimum(a[:, 1], b[:, 1]), c[:, 1])), 0).astype(int)
    low = np.minimum(np.floor(np.maximum(np.maximum(a[:, 1], b[:, 1]), c[:, 1])), size - 1).astype(int)
    seen = np.flatnonzero((np.abs(area) > 1e-8) & (low >= top))
    if not len(seen): return
    a, b, c, area, top, low = (v[seen] for v in (a, b, c, area, top, low))
    # the share of each corner in a point is u*x + v*y + w; inside, all three are above zero
    shares = []
    for q, r in ((b, c), (c, a), (a, b)):
        shares.append(((q[:, 1] - r[:, 1]) / area, (r[:, 0] - q[:, 0]) / area, (q[:, 0] * r[:, 1] - q[:, 1] * r[:, 0]) / area))
    slope = [sum(s[k] * v[:, 2] for s, v in zip(shares, (a, b, c))) for k in range(3)]      # nearness, likewise
    row, step = spread(low - top + 1)
    y = top[row] + step
    left, right = np.zeros(len(row)), np.full(len(row), size - 1.)
    left = np.maximum(left, np.minimum(np.minimum(a[:, 0], b[:, 0]), c[:, 0])[row])
    right = np.minimum(right, np.maximum(np.maximum(a[:, 0], b[:, 0]), c[:, 0])[row])
    with np.errstate(divide="ignore", invalid="ignore"):
        for u, v, w in shares:
            edge = -(v[row] * y + w[row] + 1e-5) / u[row]
            left, right = np.where(u[row] > 0, np.maximum(left, edge), left), np.where(u[row] < 0, np.minimum(right, edge), right)
    left, right = np.ceil(left).astype(int), np.floor(right).astype(int)
    wide = np.maximum(right - left + 1, 0)
    ends = np.r_[0, np.searchsorted(np.cumsum(wide), np.arange(PIXELS, wide.sum() + PIXELS, PIXELS), "right")]
    ends[-1] = len(wide)
    for i, j in zip(ends[:-1], ends[1:]):
        k, x = spread(wide[i:j])
        k += i
        t = row[k]
        x += left[k]
        at = y[k] * size + x
        near = (slope[0][t] * x + slope[1][t] * y[k] + slope[2][t]).astype("f")
        front = near >= best[at]
        if behind is not None: front &= near < behind[at]
        at, near, t = at[front], near[front], t[front]
        np.maximum.at(best, at, near)
        won = near == best[at]
        owner[at[won]] = first + seen[t[won]]


def picture(parts, yaw, pitch=0, centre=(0, 300, 690), span=480, size=480, fine=2, outwards=False):
    """parts: (points, triangles, light colour, shade colour), colours 0 to 1. centre: the point in the picture's middle; span: how much of the mesh the picture is wide.
    outwards: take the faces as they are wound, as for a glTF file, which fixes the side. Otherwise it is guessed for each part whether they are wound inwards, which is safe for simple closed solids only: a thin piece on both sides of the body, or an inner wall, can come out in the wrong tone.
    Returns the picture (size x size x 3, 0 to 255) and the nearness of every pixel at fine times that size, NOTHING where it is empty."""
    w = size * fine
    M = axes(yaw, pitch)
    best, owner = np.full(w * w, NOTHING, "f"), np.full(w * w, -1)
    P, T, tone, colour, points, faces = [], [], [], [], 0, 0
    for V, t, light, shade in parts:
        n = normals(V, t)
        if not outwards and np.einsum("ij,ij->i", n, V - V.mean(0)).mean() < 0: n = -n      # faces wound the other way
        p = ((V - np.asarray(centre, float)) @ M.T) * [w / span, w / span, 1] + [w / 2, w / 2, 0]
        cover(p, t, w, best, owner, faces)
        P.append(p); T.append(np.asarray(t) + points); tone.append((n @ M.T) @ LIGHT - .1); colour.append(np.repeat([[light, shade]], len(t), 0))
        points += len(V); faces += len(t)
    out = np.full((w * w, 3), 255, "u1")
    at = np.flatnonzero(owner >= 0)
    if len(at):
        P, T, tone, colour = np.vstack(P), np.vstack(T), np.concatenate(tone), np.vstack(colour)
        t = T[owner[at]]
        a, b, c = (P[t[:, k]] for k in range(3))
        x, y = at % w - a[:, 0], at // w - a[:, 1]
        b, c = b - a, c - a
        area = b[:, 0] * c[:, 1] - b[:, 1] * c[:, 0]
        s, r = (x * c[:, 1] - y * c[:, 0]) / area, (y * b[:, 0] - x * b[:, 1]) / area
        lit = (1 - s - r) * tone[t[:, 0]] + s * tone[t[:, 1]] + r * tone[t[:, 2]] > 0
        out[at] = colour[owner[at], np.where(lit, 0, 1)] * 255 + .5
    return out.reshape(size, fine, size, fine, 3).mean((1, 3)), best.reshape(w, w)


def relief(near, span, colour=(226, 214, 204)):
    """The same view in clay, shaded by its slope with light from the upper left: shows dents and flat places that two tones hide. near, span: from and for picture(); as many pixels as near has."""
    near = np.where(near > NOTHING / 10, near, np.nan)
    down, right = np.gradient(near, span / len(near))
    lit = (.45 * right + .5 * down + .74) / np.sqrt(1 + right ** 2 + down ** 2) / .9995
    return np.where(np.isnan(lit)[..., None], 255, np.clip(.25 + .75 * np.nan_to_num(lit), .1, 1)[..., None] * colour)


def edges(near, span, centre_x, centre_y):
    """For every row that is not empty: its height, the left and the right edge of what is drawn, in the mesh's units. near: from picture()."""
    m = near > NOTHING / 10
    n = len(m)
    y = np.flatnonzero(m.any(1))
    left, right = np.argmax(m[y], 1), n - np.argmax(m[y][:, ::-1], 1)
    return np.stack([(y + .5 - n / 2) * span / n + centre_y, (left - n / 2) * span / n + centre_x, (right - n / 2) * span / n + centre_x], 1)


def save(picture, file):
    """Writes an RGB picture (rows x columns x 3, 0 to 255) as PNG."""
    a = np.clip(picture, 0, 255).astype("u1")
    h, w = a.shape[:2]
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    rows = np.hstack([np.zeros((h, 1), "u1"), a.reshape(h, -1)]).tobytes()
    with open(file, "wb") as f: f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows, 6)) + chunk(b"IEND", b""))


def load(file):
    """Reads a PNG of 8 bits a channel, not interlaced, as RGB (rows x columns x 3, 0 to 255, float). What is transparent is laid on white."""
    d = open(file, "rb").read()
    if d[:8] != b"\x89PNG\r\n\x1a\n": raise ValueError(f"{file} is not a PNG")
    at, data = 8, b""
    while at < len(d):
        n, kind = struct.unpack(">I4s", d[at:at + 8])
        body = d[at + 8:at + 8 + n]
        if kind == b"IHDR": w, h, bits, form, _, _, laced = struct.unpack(">IIBBBBB", body)
        if kind == b"IDAT": data += body
        at += n + 12
    if bits != 8 or laced or form not in (0, 2, 4, 6): raise ValueError(f"{file}: only PNG with 8 bits a channel, no palette and not interlaced; save it anew as such")
    c = {0: 1, 2: 3, 4: 2, 6: 4}[form]
    raw = np.frombuffer(zlib.decompress(data), "u1").reshape(h, w * c + 1)
    kind, raw = raw[:, 0], raw[:, 1:].reshape(h, w, c).astype(int)
    if not kind.any(): a = raw
    else:      # every pixel is told from its left, upper and upper left neighbour: one slanting line after the other, from the top left corner
        a = np.zeros((h + 1, w + 1, c), int)
        for s in range(h + w - 1):
            y = np.arange(max(0, s - w + 1), min(h, s + 1)); x = s - y
            left, up, both = a[y + 1, x], a[y, x + 1], a[y, x]
            k = kind[y][:, None]
            p = left + up - both
            dl, du, db = abs(p - left), abs(p - up), abs(p - both)
            guess = np.where(k == 1, left, np.where(k == 2, up, np.where(k == 3, (left + up) // 2, np.where(k == 4, np.where((dl <= du) & (dl <= db), left, np.where(du <= db, up, both)), 0))))
            a[y + 1, x + 1] = (raw[y, x] + guess) & 255
        a = a[1:, 1:]
    a, clear = a.astype(float), (a[..., -1:] / 255 if c in (2, 4) else 1.)
    return (np.repeat(a[..., :1], 3, 2) if c < 3 else a[..., :3]) * clear + 255 * (1 - clear)
