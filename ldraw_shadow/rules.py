"""Rules that infer LDCad snap metas from a part's geometry.

Each rule takes the part's pyldraw3 ``PartGeometry`` and its ``Faces`` and
returns the ``0 !LDCAD SNAP_*`` lines for the shadow file, or ``None`` when it
cannot explain the part.
"""

import math

STUD_PITCH = 20
STUD_RADIUS = 6
STUD_HEIGHT = 4
PLATE_HEIGHT = 8  # body of a plate or tile
CEILING = 4  # underside of the 4 LDU top: the roof of the cavity studs enter
WALL = 2  # outline needed around a stud's circle to hold it


def plate_underside(geometry, faces):
    """Stud receptacles under a plate or tile, in the cells around its open stud tubes.

    Each open tube (``stud4``) holds a stud in the four cells diagonal to it. A
    cell counts when a stud fits there: its circle lies under the cavity ceiling
    and, with a wall around it, inside the part's outline. That follows angled,
    rounded and notched outlines as the official shadows do. Declines other tube
    or primitive kinds, other heights, and tubes off one common stud grid.
    """
    box, tubes = geometry.bounds, geometry.receptacles
    if box is None or not tubes or any(tube.name != "stud4" for tube in tubes):
        return None
    if (_round(box.min.y), _round(box.max.y)) not in ((0, PLATE_HEIGHT), (-STUD_HEIGHT, PLATE_HEIGHT)):
        return None
    if len({(_round(t.position.x) % STUD_PITCH, _round(t.position.z) % STUD_PITCH) for t in tubes}) != 1:
        return None  # tubes turned or shifted off one stud grid

    outline = faces.footprint(geometry.code)
    ceiling = faces.footprint(geometry.code, y=CEILING)
    cells = {
        (x, z)
        for x, z in _sockets(tubes)
        if outline.covers(_circle(x, z, STUD_RADIUS + WALL)).all()
        # Edge cells touch the inner wall exactly, so test a hair inside the stud's circle.
        and ceiling.covers(_circle(x, z, STUD_RADIUS - 0.1)).all()
    }
    return _receptacle_lines(cells, PLATE_HEIGHT) if cells else None


def _sockets(tubes):
    """Cells a stud can enter around open tubes: each tube's four diagonal neighbours."""
    half = STUD_PITCH / 2
    return {
        (_round(tube.position.x + dx), _round(tube.position.z + dz))
        for tube in tubes
        for dx in (-half, half)
        for dz in (-half, half)
    }


def _circle(x, z, radius):
    """The centre and eight points around a circle at (x, z)."""
    return [(x, z)] + [(x + radius * math.cos(i * math.pi / 4), z + radius * math.sin(i * math.pi / 4)) for i in range(8)]


def receptacle_lines(positions):
    """SNAP_CYL lines for stud receptacles at (x, y, z) ``positions``."""
    levels = sorted({y for _, y, _ in positions})
    return [line for y in levels for line in _receptacle_lines({(x, z) for x, at, z in positions if at == y}, y)]


def _receptacle_lines(cells, y):
    """SNAP_CYL lines for receptacles at ``cells`` (x, z): one grid for a full rectangle, else one per row run."""
    xs, zs = sorted({x for x, _ in cells}), sorted({z for _, z in cells})
    if cells == {(x, z) for x in xs for z in zs} and _evenly_spaced(xs) and _evenly_spaced(zs):
        grid = f"C {len(xs)} C {len(zs)} {STUD_PITCH} {STUD_PITCH}" if len(cells) > 1 else None
        return [_receptacle(_middle(xs), y, _middle(zs), grid)]
    lines = []
    for z in zs:
        for run in _runs(sorted(x for x, row in cells if row == z)):
            grid = f"C {len(run)} 1 {STUD_PITCH} {STUD_PITCH}" if len(run) > 1 else None
            lines.append(_receptacle(_middle(run), y, z, grid))
    return lines


def _receptacle(x, y, z, grid):
    pos = " ".join(_number(v) for v in (x, y, z))
    line = f"0 !LDCAD SNAP_CYL [gender=F] [caps=one] [secs=R 6 4] [pos={pos}]"
    return f"{line} [grid={grid}]" if grid else line


def _runs(xs):
    """Split sorted stud positions into runs one stud pitch apart."""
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
    return round(value, 3) + 0.0  # + 0.0 turns -0.0 into 0.0


def _number(value):
    return f"{_round(value):g}"
