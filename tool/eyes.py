"""An eye that turns: white, iris and glint under lids of skin. The lashes, and the numbers, are the character's own."""
from kit import *

def lids(surface, xs, up, low, lift, material="skin_lid", deep=(15, 23)):
    """Skin above and below an eye's opening, lying over the iris (raised by lift at the opening, sinking into the face further out): the iris can move freely and is hidden as by real lids, whatever the eye does."""
    h = np.r_[-.3, np.linspace(.8, 1, 5) * lift]
    return between(surface, xs, lambda x: up(x) - deep[0], up, h, material, 6) + between(surface, xs, low, lambda x: low(x) + deep[1], h[::-1], material, 6)

def eye(surface, side, s, up, low, ends, iris, glint, lid=0, lifts=(1.8, 2.4, 3.0, 3.6), deep=(15, 23)):
    """surface: the face, with x running outwards from the nose; side: 1 its left eye, -1 its right.
    up, low: the opening's edges over x between ends (inner, outer), in the state s; lid: how far closed that is.
    iris: (x, v, half width, half height) looking ahead; glint: the same, from the iris's middle, x to the picture's right. s may hold gx, gy: how far the iris goes to its left and down."""
    a, b = ends; mid, half = (a + b) / 2, (b - a) / 2; gx, gy = side * s.get("gx", 0), s.get("gy", 0); i, j, rx, ry = iris; i, j = i + gx, j + gy; room = deep[0] * 2 / 3; x, v, w, h = glint
    hole = (up, low) if lid > .5 else (lambda x: up(x) - room, lambda x: low(x) + room); across = lambda r: mid - r * np.cos(np.linspace(0, np.pi, 41))
    return between(surface, across(half), up, low, lifts[0], "eye_white", 12) + disc(surface, i, j, rx - .08 * abs(gx), ry, lifts[1], "iris", hole) \
        + disc(surface, i + side * x - .3 * gx, j + v - .3 * gy, w, h, lifts[2], "iris_star", hole) + lids(surface, across(half * 1.06), up, low, lifts[3], deep=deep)   # the glint is the light's: it stays behind a little
