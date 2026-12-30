"""A closed form from a formula: field(x, y, z) says how far inside a point lies (above zero inside, below outside), and nets() makes a mesh of its edge. For a head: the outlines of the drawings give the formula. numpy only; units are the caller's."""
import numpy as np


def least(a, b, soft):
    """The smaller of two fields, so what lies in both forms; their meeting is rounded over about soft units. -least(-a, -b, soft) joins them instead."""
    t = np.clip(.5 + .5 * (a - b) / soft, 0, 1)
    return b * t + a * (1 - t) - soft * t * (1 - t)


def nets(field, low, high, step):
    """Points (n x 3) and four-cornered faces of the field's edge inside the box from low to high, about step apart. The field must be below zero at the box's sides.
    One point in every cell that the edge crosses, in the middle of the crossings (surface nets), so that no slivers come out."""
    axes = [np.arange(a, b + step, step) for a, b in zip(low, high)]
    value = np.stack([field(*np.meshgrid(axes[0], y, axes[2], indexing="ij"))[:, 0] for y in axes[1]], 1).astype("f")
    inside = value > 0
    corners = np.stack(np.meshgrid(*[[0, 1]] * 3, indexing="ij"), -1).reshape(-1, 3)
    size = np.array(value.shape) - 1
    count = sum(inside[i:i + size[0], j:j + size[1], k:k + size[2]].astype(int) for i, j, k in corners)
    cell = np.argwhere((count > 0) & (count < 8))
    number = -np.ones(size, int)
    number[tuple(cell.T)] = np.arange(len(cell))
    points, crossings = np.zeros((len(cell), 3)), np.zeros(len(cell))
    for i in range(8):
        for j in range(i + 1, 8):
            if np.abs(corners[i] - corners[j]).sum() != 1: continue      # not an edge of the cell
            a, b = value[tuple((cell + corners[i]).T)], value[tuple((cell + corners[j]).T)]
            cut = (a > 0) != (b > 0)
            points[cut] += corners[i] + (corners[j] - corners[i]) * (a[cut] / (a[cut] - b[cut]))[:, None]
            crossings[cut] += 1
    points = (cell + points / crossings[:, None]) * step + np.array(low)
    faces, unit = [], np.eye(3, dtype=int)
    for axis in range(3):      # a face for every step of the grid that crosses the edge, between the four cells round it
        u, w = unit[(axis + 1) % 3], unit[(axis + 2) % 3]
        here = inside[tuple(slice(0, -1) if i == axis else slice(1, -1) for i in range(3))]
        there = inside[tuple(slice(1, None) if i == axis else slice(1, -1) for i in range(3))]
        at = np.argwhere(here != there)
        out = here[tuple(at.T)]
        at = at + 1 - unit[axis]
        f = np.stack([number[tuple((at - o).T)] for o in (0 * u, u, u + w, w)], 1)
        f[~out] = f[~out][:, ::-1]
        faces.append(f)
    return points, np.vstack(faces)
