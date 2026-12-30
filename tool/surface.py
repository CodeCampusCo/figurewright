"""A mesh as a surface to draw on: the parts of a face are given by where they are seen from the front (or a side), and this puts them on the skin.
The shapes of kit.py (between, disc, stroke) take it as their surface. Units and axes as in draw.py: x to the picture's right, y down, z away from the viewer of the front."""
import numpy as np
import draw


class Surface:
    def __init__(self, points, triangles, centre, span=200, fine=6, side=0):
        """side: 0 seen from the front, places are (x, y); 1 or -1 seen from that side, places are (z, y).
        centre: the point in the middle of what is looked at; span: how wide that is; fine: samples to a unit. Read places inside the outline only: beside it there is no surface (nan)."""
        near = draw.picture([(points, triangles, [1] * 3, [1] * 3)], 90 * side, 0, centre, span, span, fine)[1]
        self.map, self.centre, self.span, self.fine, self.side = np.where(near > draw.NOTHING / 10, near, np.nan), centre, span, fine, side

    def near(self, u, y):
        """How far the surface stands towards the viewer at (u, y), from the centre."""
        u, y = np.asarray(u, float), np.asarray(y, float)
        if self.side < 0: u = 2 * self.centre[2] - u      # from this side z runs to the left
        a = (u - (self.centre[2] if self.side else 0) + self.span / 2) * self.fine - .5
        b = (y - self.centre[1] + self.span / 2) * self.fine - .5
        i, j = np.floor(a).astype(int), np.floor(b).astype(int)
        p, q, m = a - i, b - j, self.map
        return (m[j, i] * (1 - p) + m[j, i + 1] * p) * (1 - q) + (m[j + 1, i] * (1 - p) + m[j + 1, i + 1] * p) * q

    def on(self, u, y, lift=0):
        """The points (x, y, z) seen at (u, y), raised by lift along the surface's normal."""
        if np.ndim(lift) == 3: lift = lift[..., 0]      # the kit gives one lift for each row, with an axis more
        u, y = np.broadcast_arrays(np.asarray(u, float), np.asarray(y, float))
        e = .8
        n = self.near(u, y)
        across, down = (self.near(u + e, y) - self.near(u - e, y)) / (2 * e), (self.near(u, y + e) - self.near(u, y - e)) / (2 * e)
        k = np.sqrt(1 + across ** 2 + down ** 2)
        a, b, c = u - lift * across / k, y - lift * down / k, n + lift / k
        return np.stack([self.side * c, b, a], -1) if self.side else np.stack([a, b, self.centre[2] - c], -1)
