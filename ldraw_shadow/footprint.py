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
# Local Z of the click hinge pivot, measured from each primitive's origin.
CLICK_PIVOTS = {"clh4": 4, "clh7": 4, "clh10": 4, "clh11": 4, "clh14": 10, "clh15": -10}
CONNECTORS = set(CLICK_PIVOTS) | {"axlehol6", "zstud", "znap6", "4-8sphe", "bump5000"}
NO_TRIANGLES = np.empty((0, 3, 3))


class Faces:
    """Triangles of library files in their own coordinates, each subfile read once."""

    def __init__(self, parts):
        self.parts = parts
        self.cache = {}
        self.arcs = {}
        self.instances = {}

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

    def clearance(self, code, y, points):
        """Shortest vertical distance to the first face above each sample, or None for an open hole."""
        triangles = self.triangles(code)
        a, b, c = triangles[:, :, [0, 2]].transpose(1, 0, 2)
        area = _cross(a, b, c)
        depths = []
        for point in np.asarray(points):
            # Barycentric coordinates give the exact height even on a sloped roof.
            weights = np.column_stack((_cross(b, c, point), _cross(c, a, point), _cross(a, b, point)))
            inside = (weights >= -1e-8).all(axis=1) | (weights <= 1e-8).all(axis=1)
            hit = inside & (np.abs(area) > 1e-9)
            if not hit.any():
                return None
            heights = (weights[hit] * triangles[hit, :, 1]).sum(axis=1) / area[hit]
            depths.append(y - heights.max())
        return min(depths)

    def bore_length(self, code, y, radius, *, center=(0, 0)):
        """Length of a continuous round wall from the opening toward -Y."""
        triangles = self.triangles(code)
        x, z = center
        radii = np.hypot(triangles[:, :, 0] - x, triangles[:, :, 2] - z)
        walls = triangles[(abs(radii - radius) < 0.001).all(axis=1)]
        angles = np.arange(16) * np.pi / 8
        ring = np.column_stack((radius * np.cos(angles), radius * np.sin(angles))) + center
        end = y
        while len(walls):
            section = walls[abs(walls[:, :, 1].max(axis=1) - end) < 0.001]
            if not len(section):
                break
            start = section[:, :, 1].min()
            if start >= end:
                break
            # A partial arc doesn't establish a bore. Require a full circle at each end.
            vertices = section.reshape(-1, 3)
            for level in (start, end):
                points = vertices[abs(vertices[:, 1] - level) < 0.001][:, [0, 2]]
                if not (abs(ring[:, None] - points) < 0.001).all(axis=2).any(axis=1).all():
                    return 0
            end = start
        return y - end

    def partial_tubes(self, code):
        self.triangles(code)
        return self.arcs.get(code.lower().replace("\\", "/"), ())

    def click_fingers(self, code):
        return (ref for ref in self.connector_refs(code) if ref[0] in CLICK_PIVOTS)

    def connector_refs(self, code):
        """Selected connector primitives transformed through their parent subfiles."""
        self.triangles(code)
        return self.instances.get(code.lower().replace("\\", "/"), ())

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
        instances = []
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
                    if name in CONNECTORS:
                        instances.append((name, position, matrix))
                    for primitive, offset, frame in self.instances.get(name, ()):
                        instances.append((primitive, matrix @ offset + position, matrix @ frame))
        if instances:
            self.instances[key] = instances
        self.arcs[key] = arcs
        self.cache[key] = np.array(triangles).reshape(-1, 3, 3) if triangles else NO_TRIANGLES
        return self.cache[key]


class Footprint:
    """The XZ projection of a part's triangles."""

    def __init__(self, triangles):
        flat = triangles[:, :, [0, 2]]
        a, b, c = flat[:, 0], flat[:, 1], flat[:, 2]
        area = _cross(a, b, c)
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
    return (v[:, 0] - u[:, 0]) * (point[..., 1] - u[:, 1]) - (v[:, 1] - u[:, 1]) * (point[..., 0] - u[:, 0])
