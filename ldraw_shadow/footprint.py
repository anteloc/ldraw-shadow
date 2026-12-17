"""A part's outline seen from above: which XZ points its faces cover.

pyldraw3 gives a part's vertices but not its faces, so this walks the part's
type 3 and 4 lines through its subfiles, like ldraw-mujoco's ``Surfaces``.
"""

import numpy as np
from ldraw.errors import PartError
from ldraw.lines import Quadrilateral, Triangle
from ldraw.pieces import Piece

# pyldraw3 expands stud groups but does not list these arcs as studs.
TUBE_ARCS = {"1-4stud4", "2-4stud4", "3-4stud4", "1-8stud4", "3-16stud4"}
NO_TRIANGLES = np.empty((0, 3, 3))


class Faces:
    """Triangles of library files in their own coordinates, each subfile read once."""

    def __init__(self, parts):
        self.parts = parts
        self.cache = {}
        self.arcs = {}

    def footprint(self, code, y=None):
        """The part's outline from above or, given ``y``, only its horizontal faces at that height."""
        triangles = self.triangles(code)
        if y is not None:
            triangles = triangles[(np.abs(triangles[:, :, 1] - y) < 1e-6).all(axis=1)]
        return Footprint(triangles)

    def opening(self, code, y, depth):
        """Project faces crossing the last stud height of the cavity."""
        triangles = self.triangles(code)
        ys = triangles[:, :, 1]
        return Footprint(triangles[(ys.min(axis=1) <= y + 1e-6) & (ys.max(axis=1) > y - depth + 1e-6)])

    def partial_tubes(self, code):
        self.triangles(code)
        return self.arcs.get(code.lower().replace("\\", "/"), ())

    def triangles(self, code, visiting=frozenset()):
        key = code.replace("\\", "/").lower()
        if key in self.cache:
            return self.cache[key]
        if key in visiting:
            return NO_TRIANGLES  # a reference cycle draws nothing more
        try:
            objects = list(self.parts.part(code=key).objects)
        except PartError:
            return NO_TRIANGLES  # unresolvable subfile, skipped like pyldraw3 does
        triangles = []
        arcs = []
        for obj in objects:
            if isinstance(obj, Triangle | Quadrilateral):
                points = np.array([(p.x, p.y, p.z) for p in obj.points], dtype=float)
                triangles.append(points[[0, 1, 2]])
                if isinstance(obj, Quadrilateral):
                    triangles.append(points[[0, 2, 3]])
            elif isinstance(obj, Piece):
                child = self.triangles(obj.part, visiting | {key})
                if len(child):
                    matrix = np.array(obj.matrix.rows, dtype=float)
                    position = np.array((obj.position.x, obj.position.y, obj.position.z), dtype=float)
                    triangles.extend(child @ matrix.T + position)
                    name = obj.part.lower().replace("\\", "/")
                    if name in TUBE_ARCS:
                        arcs.append((position, -matrix[:, 1]))
                    for center, up in self.arcs.get(name, ()):
                        arcs.append((matrix @ center + position, matrix @ up))
        self.arcs[key] = arcs
        self.cache[key] = np.array(triangles).reshape(-1, 3, 3) if triangles else NO_TRIANGLES
        return self.cache[key]


class Footprint:
    """The XZ projection of a part's triangles."""

    def __init__(self, triangles):
        flat = triangles[:, :, [0, 2]]
        a, b, c = flat[:, 0], flat[:, 1], flat[:, 2]
        area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        self.triangles = flat[np.abs(area) > 1e-9]  # walls seen from above are lines: no cover
        self.low, self.high = self.triangles.min(axis=1), self.triangles.max(axis=1)

    def covers(self, points, tolerance=1e-6):
        """For each (x, z) point, whether some face lies over or under it."""
        points = np.asarray(points, dtype=float).reshape(-1, 2)
        return np.array([self._covers(point, tolerance) for point in points], dtype=bool)

    def _covers(self, point, tolerance):
        near = np.all((self.low - tolerance <= point) & (point <= self.high + tolerance), axis=1)
        a, b, c = (self.triangles[near][:, i] for i in range(3))
        sides = [_cross(u, v, point) for u, v in ((a, b), (b, c), (c, a))]
        inside = (np.all([s >= -tolerance for s in sides], axis=0)) | (np.all([s <= tolerance for s in sides], axis=0))
        return bool(inside.any())


def _cross(u, v, point):
    """Which side of the edge u -> v the point lies on (sign of the 2D cross product)."""
    return (v[:, 0] - u[:, 0]) * (point[1] - u[:, 1]) - (v[:, 1] - u[:, 1]) * (point[0] - u[:, 0])
