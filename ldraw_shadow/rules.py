"""Infer stud connections from the geometry of a part or subpart."""

import math
from collections import defaultdict

STUD_PITCH = 20
STUD_RADIUS = 6
STUD_HEIGHT = 4
WALL = 2

OPEN_TUBES = {"stud4", "stud4h", *(f"stud4f{n}{w}" for n in range(1, 6) for w in "nsw")}
SOLID_PINS = {"stud3", "stud3a"}


def wide_underside(geometry, faces, *, exclude=()):
    """Find cells around vertical open tubes, grouped by the local cavity roof and mouth."""
    tubes = geometry.receptacles
    if not _resolved(geometry) or not tubes or not geometry.bounds:
        return None
    if any(t.name not in OPEN_TUBES | {"stud4a"} or not _vertical(t) for t in tubes):
        return None
    groups = defaultdict(set)
    for tube in tubes:
        depth = _round(tube.up.y * STUD_HEIGHT)
        if depth not in (4, 20):
            return None
        groups[_round(tube.position.y), depth].add((_round(tube.position.x), _round(tube.position.z)))

    if all(t.name == "stud4a" for t in tubes):
        y = _round(geometry.bounds.max.y)
        centers = groups.get((y - STUD_HEIGHT, STUD_HEIGHT), set())
        if len(centers) < 3 or not _rectangle(centers):
            return None
        cells = _base_grid(faces, geometry.code, centers, y)
        if cells:
            cells = {(x, z) for x, z in cells if (x, y, z) not in exclude}
        return _receptacle_lines(cells, y, STUD_HEIGHT) if cells else None

    # Only use a partial tube to extend a grid anchored by full tubes.
    for (x, y, z), up in faces.partial_tubes(geometry.code):
        if tuple(up) == (0, 1, 0) and (group := groups.get((_round(y), 4))):
            group.add((_round(x), _round(z)))

    lines = []
    used = set()
    for (roof, depth), centers in sorted(groups.items()):
        if len({(x % STUD_PITCH, z % STUD_PITCH) for x, z in centers}) != 1:
            return None
        cells = {(x + dx, z + dz) for x, z in centers for dx in (-10, 10) for dz in (-10, 10)}
        cells = fitting_cells(faces, geometry.code, cells, roof, roof + depth)
        if cells & used:
            return None  # conflicting heights in a single cell
        used.update(cells)
        cells = {(x, z) for x, z in cells if (x, roof + depth, z) not in exclude}
        if cells:
            lines.extend(_receptacle_lines(cells, roof + depth, depth))
    return lines or None


def _rectangle(centers):
    xs = sorted({x for x, _ in centers})
    zs = sorted({z for _, z in centers})
    return len(centers) == len(xs) * len(zs) and _evenly_spaced(xs) and _evenly_spaced(zs)


def _base_grid(faces, code, centers, y):
    """stud4a often continues into a slope. Verify the whole base at the open end."""
    cells = {(x + dx, z + dz) for x, z in centers for dx in (-10, 10) for dz in (-10, 10)}
    rim = faces.footprint(code, y)
    edges = [
        (x + dx * 9, z + dz * 9)
        for x, z in cells
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))
        if (x + 20 * dx, z + 20 * dz) not in cells
    ]
    if not rim.covers(edges).all():
        return None
    opening = faces.opening(code, y, STUD_HEIGHT)
    if any(opening.covers(_circle(x, z, 5.6)).any() for x, z in cells):
        return None
    return cells


def _resolved(geometry):
    # A warning about another connector (e.g. a scaled clip) leaves the mesh intact.
    return all(str(d.code).startswith("connection.") for d in geometry.diagnostics)


def _vertical(tube):
    return tube.up.x == tube.up.z == 0 and tube.up.y > 0


def narrow_underside(geometry, faces):
    """Each pin must separate exactly two adjacent sockets on a single grid."""
    box, pins = geometry.bounds, geometry.receptacles
    if (
        not _resolved(geometry)
        or box is None
        or not pins
        or any(p.name not in SOLID_PINS or not _vertical(p) for p in pins)
    ):
        return None
    heights = {(_round(p.position.y), _round(p.up.y * STUD_HEIGHT)) for p in pins}
    if len(heights) != 1:
        return None
    roof, depth = heights.pop()
    y = _round(roof + depth)
    if abs(y - box.max.y) > 0.001:
        return None
    centers = {(_round(p.position.x), _round(p.position.z)) for p in pins}
    if len(centers) != len(pins):
        return None
    if (roof, depth) == (-4.6, 4.6):
        return _cheese_slope(geometry, faces, centers)
    if depth not in (4, 20):
        return None
    pairs = [((x - dx, z - dz), (x + dx, z + dz)) for x, z in centers for dx, dz in ((10, 0), (0, 10))]
    cells = fitting_cells(faces, geometry.code, {c for pair in pairs for c in pair}, roof, y)
    if len(cells) != len(pins) + 1 or len({(x % 20, z % 20) for x, z in cells}) != 1:
        return None
    if sum(a in cells and b in cells for a, b in pairs) != len(pins):
        return None
    return _receptacle_lines(cells, y, depth, shape="S")


def _cheese_slope(geometry, faces, centers):
    """The slanted cavity of the 31-degree cheese slope has no horizontal roof."""
    box = geometry.bounds
    count = len(centers) + 1
    if (box.min.y, box.max.y, box.min.z, box.max.z) != (-15.6, 0, -10, 10):
        return None
    if (box.min.x, box.max.x) != (-10 * count, 10 * count):
        return None
    if centers != {(x, 0) for x in range(-10 * count + 20, 10 * count, 20)}:
        return None
    mouth = faces.footprint(geometry.code, y=0)
    for x in range(-10 * (count - 1), 10 * count, 20):
        if mouth.covers(_circle(x, 0, 5.9)).any() or not mouth.covers([(x, -8), (x, 8)]).all():
            return None
    return [f"0 !LDCAD SNAP_CYL [gender=F] [caps=one] [secs=R 6 4] [grid=C {count} 1 20 0]"]


def fitting_cells(faces, code, cells, roof, y, *, margin=WALL):
    """Require a roof over the stud, room for the wall and a clear entrance."""
    outline = faces.footprint(code)
    ceiling = faces.footprint(code, y=roof)
    mouth = faces.opening(code, y, STUD_HEIGHT)
    return {
        (x, z)
        for x, z in cells
        if outline.covers(_circle(x, z, STUD_RADIUS + margin)).all()
        and ceiling.covers(_circle(x, z, STUD_RADIUS - 0.1)).all()
        and not mouth.covers(_circle(x, z, STUD_RADIUS - 0.4)).any()
    }


def _circle(x, z, radius):
    return [(x, z)] + [
        (x + radius * math.cos(i * math.pi / 4), z + radius * math.sin(i * math.pi / 4)) for i in range(8)
    ]


def _receptacle_lines(cells, y, depth, shape="R"):
    """Emit a single rectangular grid when possible, otherwise one grid per row run."""

    def line(x, z, grid=None):
        pos = " ".join(_number(v) for v in (x, y, z))
        snap = f"0 !LDCAD SNAP_CYL [gender=F] [caps=one] [secs={shape} 6 {_number(depth)}] [pos={pos}]"
        return f"{snap} [grid={grid}]" if grid else snap

    xs, zs = sorted({x for x, _ in cells}), sorted({z for _, z in cells})
    if _rectangle(cells):
        grid = None
        if len(cells) > 1:
            if shape == "S" and len(zs) == 1:
                grid = f"C {len(xs)} 1 20 0"
            elif shape == "S" and len(xs) == 1:
                grid = f"1 C {len(zs)} 0 20"
            else:
                grid = f"C {len(xs)} C {len(zs)} 20 20"
        return [line(_middle(xs), _middle(zs), grid)]
    lines = []
    for z in zs:
        for run in _runs(sorted(x for x, row in cells if row == z)):
            grid = f"C {len(run)} 1 20 20" if len(run) > 1 else None
            lines.append(line(_middle(run), z, grid))
    return lines


def _runs(xs):
    runs = []
    for x in xs:
        if runs and _round(x - runs[-1][-1]) == STUD_PITCH:
            runs[-1].append(x)
        else:
            runs.append([x])
    return runs


def _evenly_spaced(values):
    return all(_round(b - a) == STUD_PITCH for a, b in zip(values, values[1:]))


def _middle(values):
    return (values[0] + values[-1]) / 2


def _round(value):
    return round(value, 3) + 0.0


def _number(value):
    return f"{_round(value):g}"


def ordinary_studs(geometry, faces):
    """studa has no base edge and no shadow. Only exposed, upright studs qualify."""
    if not geometry.bounds or not _resolved(geometry):
        return None
    studs = [s for s in geometry.top_studs if s.name == "studa"]
    if not studs:
        return None
    y = geometry.bounds.min.y
    tops = faces.footprint(geometry.code, y)
    lines = []
    for s in studs:
        x, z = s.position.x, s.position.z
        if s.up.x or s.up.z or s.up.y != -1 or s.position.y != y + STUD_HEIGHT:
            return None
        if not tops.covers(_circle(x, z, 5.8)).all():
            return None
        pos = " ".join(_number(v) for v in (x, s.position.y, z))
        lines.append(f"0 !LDCAD SNAP_CYL [gender=M] [caps=one] [secs=R 6 4] [pos={pos}]")
    return lines
