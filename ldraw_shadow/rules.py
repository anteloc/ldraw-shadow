"""Infer stud connections from the geometry of a part or subpart."""

import math
import re
from collections import defaultdict

STUD_PITCH = 20
STUD_RADIUS = 6
STUD_HEIGHT = 4
WALL = 2

OPEN_TUBES = {"stud4", "stud4h", *(f"stud4f{n}{w}" for n in range(1, 6) for w in "nsw")}
SOLID_PINS = {"stud3", "stud3a"}
HEAD_TUBES = {"stud4", "stud4a", "stud4h", "stud4oda", "stud16a", "stud16od"}


def single_cell(description):
    """Cheap shortlist for parts whose socket may be drawn entirely with faces."""
    name = " ".join(description.split()).lstrip("~")
    return re.match(r"(?:Brick|Plate|Tile|Rock|Slope Brick \d+) 1 x 1(?: |$)", name) is not None


def hollow_hinge(description):
    return description.lstrip("~").startswith("Door ") and "Hollow Hinge" in description


def headwear(description):
    return re.match(r"~?Minifig (Hair|Helmet|Cap|Headdress|Hood|Hat|Crown|Turban|Wig)\b", description) is not None


def head_socket(geometry, faces):
    """A head stud seats inside the shell, above the bottom of the brim."""
    code = geometry.code
    if not geometry.bounds or not resolved(geometry) or len(geometry.receptacles) > 1:
        return None
    if code.startswith("s/") and "Half" in geometry.description:
        return None  # a mirrored half could contribute the same socket twice
    y = 0
    if geometry.receptacles:
        tube = geometry.receptacles[0]
        if tube.name not in HEAD_TUBES or not _vertical(tube) or tube.position.x or tube.position.z:
            return None
        y = _round(tube.position.y + STUD_HEIGHT * tube.up.y)
    if y == 0:
        if not headwear(geometry.description) and faces.parts.part(code=code).category != "Minifig Headwear":
            return None
    else:
        # Some objects double as headwear and document the second use in !KEYWORDS.
        if y <= 0 or y >= geometry.bounds.max.y or "Minifig Headdress" not in faces.parts.part(code=code).keywords:
            return None
    if not geometry.receptacles and faces.bore_length(code, y, STUD_RADIUS) < STUD_HEIGHT:
        return None
    # Split tubes leave two opposed gaps in the rim.
    rim = faces.footprint(code, y)
    if rim.covers(_circle(0, 0, 6.1)[1:]).sum() < 6:
        return None
    if faces.opening(code, y, STUD_HEIGHT).covers(_circle(0, 0, 5.8)).any():
        return None
    # The straight sides of a standard head have radius 13 from 4 to 17 LDU below the stud.
    if any(4 <= p.y - y <= 17 and math.hypot(p.x, p.z) < 12.5 for p in geometry.points):
        return None
    return _receptacle_lines({(0, 0)}, y, STUD_HEIGHT)


def hinge_socket(geometry, faces):
    """The bottom of a hollow door hinge has a shallow circular stud socket."""
    if not hollow_hinge(geometry.description) or not geometry.bounds or not resolved(geometry):
        return None
    code, y = geometry.code, geometry.bounds.max.y
    if faces.bore_length(code, y, STUD_RADIUS) != STUD_HEIGHT:
        return None
    rim = faces.footprint(code, y)
    if not rim.covers(_circle(0, 0, 7)[1:]).all():
        return None
    if not _clear_to_roof(faces, code, {(0, 0)}, y, STUD_HEIGHT):
        return None
    return _receptacle_lines({(0, 0)}, y, STUD_HEIGHT)


def single_underside(geometry, faces):
    """Measure a centered 1 x 1 cavity even when it has no tube primitive."""
    box = geometry.bounds
    if not box or not single_cell(geometry.description) or not resolved(geometry):
        return None
    if (box.min.x, box.max.x, box.min.z, box.max.z) != (-10, 10, -10, 10):
        return None
    # A stud23d is the square cavity itself. Other tubes have their own socket conventions.
    if any(t.name != "stud23d" or not _vertical(t) or t.position.x or t.position.z for t in geometry.receptacles):
        return None
    y = box.max.y
    rim = faces.footprint(geometry.code, y)
    if not rim.covers([(6.1, 0), (-6.1, 0), (0, 6.1), (0, -6.1)]).all():
        return None
    if rim.covers(_circle(0, 0, 5.9)).any():
        return None
    # Sample just inside the stud to avoid counting the cavity walls as its roof.
    points = _circle(0, 0, 3) + _circle(0, 0, STUD_RADIUS - 0.001)[1:]
    clearance = faces.clearance(geometry.code, y, points)
    if clearance is None or clearance < STUD_HEIGHT - 1e-6:
        return None
    # Roland uses a round four-unit socket on the 31-degree slope despite its square rim.
    if geometry.description.lstrip("~").startswith("Slope Brick 31 "):
        return ["0 !LDCAD SNAP_CYL [gender=F] [caps=one] [secs=R 6 4]"] if y == 0 else None
    depth = math.floor(clearance + 1e-6)
    corners = [(x, z) for x in (-5.5, 5.5) for z in (-5.5, 5.5)]
    shape = "R" if rim.covers(corners).any() else "S"
    return _receptacle_lines({(0, 0)}, y, depth, shape)


def isolated_tube(geometry, faces):
    """Distinguish a free-standing tube from the center of a round base."""
    if not resolved(geometry) or not geometry.bounds or len(geometry.receptacles) != 1:
        return None
    tube = geometry.receptacles[0]
    if tube.name != "stud4" or not _vertical(tube) or tube.position.x or tube.position.z:
        return None
    y = _round(tube.position.y + STUD_HEIGHT * tube.up.y)
    if y != _round(geometry.bounds.max.y):
        return None
    code = geometry.code
    rim = faces.footprint(code, y)
    if not rim.covers(_circle(0, 0, 7)[1:]).all() or rim.covers(_circle(0, 0, 5.8)).any():
        return None
    if any(rim.covers(_circle(0, 0, r)[1:]).any() for r in (9, 16, 19.5)):
        return None
    # A round base holds four studs against an outer ring or four short walls.
    grid = []
    walls = rim.covers(_circle(0, 0, 18)[1::2])
    outer = rim.covers(_circle(0, 0, 21)[1:])
    if walls.any() or outer.any():
        if not (walls.all() or outer.all()):
            return None
        cells = {(x, z) for x in (-10, 10) for z in (-10, 10)}
        clearance = faces.clearance(code, y, [p for x, z in cells for p in _circle(x, z, 5.6)])
        if clearance is None or clearance < STUD_HEIGHT - 1e-6:
            return None
        grid = _receptacle_lines(cells, y, min(clearance, STUD_HEIGHT * tube.up.y))
    # A shoulder can narrow the opening before the end of the tube primitive.
    ring = _circle(0, 0, 5.8)[1:]
    depth = faces.clearance(code, y, ring)
    if depth is None or not STUD_HEIGHT <= _round(depth) <= _round(STUD_HEIGHT * tube.up.y):
        return None
    roof = _round(y - depth)
    cap = faces.footprint(code, roof)
    if not cap.covers(ring).all():
        return None
    center = _circle(0, 0, 3.8)
    if cap.covers(center).all():
        if grid:
            return grid
        middle = faces.clearance(code, y, center)
        if middle is None or middle < depth - 1e-6:
            return None
        return _receptacle_lines({(0, 0)}, y, depth)
    if faces.footprint(code).covers(center).any():
        return None
    bore = faces.bore_length(code, roof, 4)
    if not bore:
        return None
    sections = f"R 6 {_number(depth)} R 4 {_number(bore)}"
    return [*grid, f"0 !LDCAD SNAP_CYL [gender=F] [caps=none] [secs={sections}] [pos=0 {_number(y)} 0]"]


def capped_tubes(geometry, faces):
    """A stud4a can form only the last section of a longer, closed bore."""
    tubes = geometry.receptacles
    if not geometry.bounds or not resolved(geometry) or len(tubes) not in (1, 2):
        return None
    if not any(t.name == "stud4a" for t in tubes):
        return None
    if any(t.name not in {"stud4", "stud4a"} or not _vertical(t) for t in tubes):
        return None
    centers = {(t.position.x, t.position.z) for t in tubes}
    if len(centers) != len(tubes) or not _rectangle(centers):
        return None
    mouths = [_round(t.position.y + STUD_HEIGHT * t.up.y) for t in tubes]
    if max(mouths) - min(mouths) > 0.01:
        return None
    if len(tubes) == 1 and mouths[0] != _round(geometry.bounds.max.y):
        return None
    # Check for surrounding walls. On a pair the second tube occupies the outer rings.
    radii = (9, 16, 18, 19.5, 21) if len(tubes) == 1 else (9,)
    code = geometry.code
    lines = []
    for tube, y in zip(tubes, mouths):
        center = tube.position.x, tube.position.z
        rim = faces.footprint(code, y)
        if not rim.covers(_circle(*center, 7)[1:]).all():
            return None
        if any(rim.covers(_circle(*center, r)[1:]).any() for r in radii):
            return None
        depth = faces.bore_length(code, y, STUD_RADIUS, center=center)
        if depth < STUD_HEIGHT or not _clear_to_roof(faces, code, {center}, y, depth):
            return None
        lines.extend(_receptacle_lines({center}, y, depth))
    return lines


def supported_grid(geometry, faces):
    """Measure a complete tube grid even when the roof slopes or steps above it."""
    if not geometry.bounds or not resolved(geometry):
        return None
    tubes = [t for t in geometry.receptacles if t.name == "stud4a"]
    if not tubes or not all(_vertical(t) for t in tubes):
        return None
    y = _round(geometry.bounds.max.y)
    if any(_round(t.position.y + STUD_HEIGHT * t.up.y) != y for t in tubes):
        return None
    # A sloped extension at the top of a tube shares its center.
    for t in geometry.receptacles:
        if t.name == "stud4a":
            continue
        if t.name != "stud4s" or t.up.y >= 0 or not any(t.position == a.position for a in tubes):
            return None
    centers = {(t.position.x, t.position.z) for t in tubes}
    if len(centers) != len(tubes) or not _rectangle(centers):
        return None
    cells = _base_grid(faces, geometry.code, centers, y)
    if not cells:
        return None
    points = [p for x, z in cells for p in _circle(x, z, STUD_RADIUS - 0.001)]
    depth = faces.clearance(geometry.code, y, points)
    if depth is None or depth < STUD_HEIGHT - 1e-6:
        return None
    return _receptacle_lines(cells, y, math.floor(depth + 1e-6))


def partial_grid(geometry, faces):
    """Keep individually supported cells when a rectangular tube grid has open edges."""
    if not geometry.bounds or not resolved(geometry):
        return None
    y = _round(geometry.bounds.max.y)
    tubes = []
    for tube in geometry.receptacles:
        if tube.name == "stud2s" and tube.up.y < 0 and tube.position.y <= y - STUD_HEIGHT:
            continue  # top stud extensions above the cavity
        if tube.name not in {"stud4", "stud4a"} or not _vertical(tube):
            return None
        tubes.append(tube)
    if len(tubes) < 4:
        return None
    heights = {(_round(t.position.y), _round(t.up.y * STUD_HEIGHT)) for t in tubes}
    if len(heights) != 1:
        return None
    roof, depth = heights.pop()
    if depth < STUD_HEIGHT or _round(roof + depth) != y:
        return None
    centers = {(t.position.x, t.position.z) for t in tubes}
    if len(centers) != len(tubes) or not _rectangle(centers):
        return None
    cells = {(x + dx, z + dz) for x, z in centers for dx in (-10, 10) for dz in (-10, 10)}
    rim = faces.footprint(geometry.code, y)
    supported = set()
    for x, z in fitting_cells(faces, geometry.code, cells, roof, y):
        # Three consecutive empty samples leave at least a half-circle between contacts.
        ring = _circle(x, z, STUD_RADIUS + 0.25)[1:]
        hits = rim.covers(ring + ring[:2])
        if all(hits[i : i + 3].any() for i in range(len(ring))):
            supported.add((x, z))
    if not supported or not _clear_to_roof(faces, geometry.code, supported, y, depth):
        return None
    return _receptacle_lines(supported, y, depth)


def wide_underside(geometry, faces, *, exclude=()):
    """Find cells around vertical open tubes, grouped by the local cavity roof and mouth."""
    tubes = geometry.receptacles
    if not resolved(geometry) or not tubes or not geometry.bounds:
        return None
    if any(t.name not in OPEN_TUBES | {"stud4a"} or not _vertical(t) for t in tubes):
        return None
    groups = defaultdict(set)
    for tube in tubes:
        depth = _round(tube.up.y * STUD_HEIGHT)
        groups[_round(tube.position.y), depth].add((_round(tube.position.x), _round(tube.position.z)))

    if any(depth not in (4, 20) for roof, depth in groups):
        if len(groups) != 1 or len(tubes) < 2 or any(t.name != "stud4" for t in tubes):
            return None
        (roof, depth), centers = groups.popitem()
        y = _round(roof + depth)
        if depth < STUD_HEIGHT or y != _round(geometry.bounds.max.y):
            return None
        if len(centers) != len(tubes) or not _rectangle(centers):
            return None
        cells = _base_grid(faces, geometry.code, centers, y)
        if not cells or not _clear_to_roof(faces, geometry.code, cells, y, depth):
            return None
        cells = {(x, z) for x, z in cells if (x, y, z) not in exclude}
        return _receptacle_lines(cells, y, depth) if cells else None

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
    """Verify the perimeter walls and every opening of a rectangular tube grid."""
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


def _clear_to_roof(faces, code, cells, y, depth):
    """Check that the measured depth reaches a flat roof across every stud."""
    roof = faces.footprint(code, _round(y - depth))
    for x, z in cells:
        points = _circle(x, z, STUD_RADIUS - 0.001)
        if not roof.covers(points).all():
            return False
        clearance = faces.clearance(code, y, points)
        if clearance is None or abs(clearance - depth) > 0.001:
            return False
    return True


def resolved(geometry):
    # A warning about another connector (e.g. a scaled clip) leaves the mesh intact.
    return all(str(d.code).startswith("connection.") for d in geometry.diagnostics)


def _vertical(tube):
    return tube.up.x == tube.up.z == 0 and tube.up.y > 0


def narrow_underside(geometry, faces):
    """Each pin must separate two adjacent sockets."""
    box = geometry.bounds
    pins = [p for p in geometry.receptacles if not (p.name == "stud4" and p.up.y == 0)]
    if (
        not resolved(geometry)
        or box is None
        or not pins
        or any(p.name not in SOLID_PINS or not _vertical(p) for p in pins)
    ):
        return None
    side_tubes = len(pins) != len(geometry.receptacles)
    if side_tubes and len(pins) != 1:
        return None
    heights = {(_round(p.position.y), _round(p.up.y * STUD_HEIGHT)) for p in pins}
    if len(heights) != 1:
        return _stepped_rows(geometry, faces)
    roof, depth = heights.pop()
    y = _round(roof + depth)
    local_pair = side_tubes or abs(y - box.max.y) > 0.001
    if local_pair and (len(pins) != 1 or depth != STUD_HEIGHT):
        return None
    centers = {(_round(p.position.x), _round(p.position.z)) for p in pins}
    if len(centers) != len(pins):
        return None
    if (roof, depth) == (-4.6, 4.6):
        return _cheese_slope(geometry, faces, centers)
    if depth < STUD_HEIGHT:
        return None
    pairs = [((x - dx, z - dz), (x + dx, z + dz)) for x, z in centers for dx, dz in ((10, 0), (0, 10))]
    cells = fitting_cells(faces, geometry.code, {c for pair in pairs for c in pair}, roof, y)
    if len({(x % 20, z % 20) for x, z in cells}) != 1:
        return None
    fitting = [(a, b) for a, b in pairs if a in cells and b in cells]
    if len(fitting) != len(pins):
        return None
    if depth in (4, 20):
        if len(cells) != len(pins) + 1:
            return None
        if local_pair:
            rim = faces.footprint(geometry.code, y)
            if not all(rim.covers(_circle(x, z, 6.1)[1::2]).all() for x, z in cells):
                return None
            if not _clear_to_roof(faces, geometry.code, cells, y, depth):
                return None
        return _receptacle_lines(cells, y, depth, shape="S")

    # Separate parallel rows can share a roof with empty space between them.
    rows = defaultdict(set)
    a, b = fitting[0]
    fixed = 0 if a[0] == b[0] else 1
    for a, b in fitting:
        if a[fixed] != b[fixed]:
            return None
        rows[a[fixed]].update((a, b))
    if set().union(*rows.values()) != cells or not all(_rectangle(row) for row in rows.values()):
        return None
    rim = faces.footprint(geometry.code, y)
    if not all(rim.covers(_circle(x, z, 8.5)[1::2]).all() for x, z in cells):
        return None
    if not _clear_to_roof(faces, geometry.code, cells, y, depth):
        return None
    return [line for _, row in sorted(rows.items()) for line in _receptacle_lines(row, y, depth, "S")]


def _row_cells(centers):
    if len(centers) < 2:
        return None
    xs, zs = (sorted(set(axis)) for axis in zip(*centers))
    if len(xs) > 1 and len(zs) > 1:
        return None
    axis = xs if len(zs) == 1 else zs
    if any(b - a not in (STUD_PITCH, 2 * STUD_PITCH) for a, b in zip(axis, axis[1:])):
        return None
    dx, dz = (10, 0) if len(zs) == 1 else (0, 10)
    return {(x + sign * dx, z + sign * dz) for x, z in centers for sign in (-1, 1)}


def _stepped_rows(geometry, faces):
    """Slides and stairs have independent socket rows at different levels."""
    levels = defaultdict(dict)
    for pin in geometry.receptacles:
        y = _round(pin.position.y + pin.up.y * STUD_HEIGHT)
        center = (_round(pin.position.x), _round(pin.position.z))
        if center in levels[y]:
            return None
        levels[y][center] = _round(pin.position.y)
    if len(levels) < 2 or abs(max(levels) - geometry.bounds.max.y) > 0.01:
        return None
    groups = defaultdict(set)
    used = set()
    for y, pins in levels.items():
        # Pins under a curved roof can vary in length. Separate parallel rows by roof only if needed.
        rows = [_row_cells(pins)]
        if not rows[0]:
            by_roof = defaultdict(list)
            for center, roof in pins.items():
                by_roof[roof].append(center)
            rows = [_row_cells(row) for row in by_roof.values()]
        rim = faces.footprint(geometry.code, y)
        for cells in rows:
            if not cells or used & cells:
                return None
            used.update(cells)
            for x, z in cells:
                edges = [(x + 8.5, z), (x - 8.5, z), (x, z + 8.5), (x, z - 8.5)]
                if rim.covers(edges).sum() < 3:
                    return None
                depth = faces.clearance(geometry.code, y, _circle(x, z, STUD_RADIUS - 0.001))
                if depth is None or depth < STUD_HEIGHT - 1e-6:
                    return None
                groups[y, math.floor(depth + 1e-6)].add((x, z))
    return [line for (y, depth), cells in sorted(groups.items()) for line in _receptacle_lines(cells, y, depth, "S")]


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
    if not geometry.bounds or not resolved(geometry):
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
