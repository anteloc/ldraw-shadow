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
BRICK_HEIGHT = 24
TOP = 4  # thickness of the top; its underside is the roof of the cavity studs enter
CEILING = TOP
WALL = 2  # outline needed around a stud's circle to hold it

# Stud tube primitives by what they do: variants with fillets or an extended hole work like stud4.
# stud4a and the sloped stud4s/stud4s2 are left out: they mostly sit inside slopes, where the
# rules disagreed with the official shadows on 83% and 100% of the parts using them.
OPEN_TUBES = {"stud4", "stud4h", *(f"stud4f{n}{w}" for n in range(1, 6) for w in "nsw")}
SOLID_PINS = {"stud3", "stud3a"}


def wide_underside(geometry, faces):
    """Stud receptacles under a plate, tile or brick, in the cells around its open stud tubes.

    Each open tube (``stud4`` and its variants) holds a stud in the four cells diagonal to it. A
    cell counts when a stud fits there: its circle lies under the cavity ceiling
    and, with a wall around it, inside the part's outline. That follows angled,
    rounded and notched outlines as the official shadows do. Declines other tube
    or primitive kinds, other heights, and tubes off one common stud grid.
    """
    box, tubes = geometry.bounds, geometry.receptacles
    if box is None or not tubes or any(tube.name not in OPEN_TUBES for tube in tubes):
        return None
    if (height := _body_height(box)) is None:
        return None
    if len({(_round(t.position.x) % STUD_PITCH, _round(t.position.z) % STUD_PITCH) for t in tubes}) != 1:
        return None  # tubes turned or shifted off one stud grid

    cells = _fitting(faces, geometry.code, _sockets(tubes))
    return _receptacle_lines(cells, height) if cells else None


def narrow_underside(geometry, faces):
    """Stud receptacles under a 1-wide plate, tile or brick, as the official 1 x N shadows have them.

    A 1-wide underside holds studs between solid pins (``stud3``, ``stud3a``) on the borders of
    its cells. With a pin on every border and a stud fitting in every cell, each
    cell gets a square receptacle. Declines rows along Z.
    """
    box, pins = geometry.bounds, geometry.receptacles
    if box is None or not pins or any(pin.name not in SOLID_PINS for pin in pins):
        return None
    if (height := _body_height(box)) is None:
        return None
    length, width = _round(box.size.x), _round(box.size.z)
    if width != STUD_PITCH or length % STUD_PITCH:
        return None

    count = int(length // STUD_PITCH)
    cx, cz = _round((box.min.x + box.max.x) / 2), _round((box.min.z + box.max.z) / 2)
    cells = [(_round(cx + (i - (count - 1) / 2) * STUD_PITCH), cz) for i in range(count)]
    borders = {(_round((a + b) / 2), cz) for (a, _), (b, _) in zip(cells, cells[1:])}
    if {(_round(pin.position.x), _round(pin.position.z)) for pin in pins} != borders:
        return None
    if _fitting(faces, geometry.code, cells) != set(cells):
        return None
    pos = " ".join(_number(v) for v in (cx, height, cz))
    return [f"0 !LDCAD SNAP_CYL [gender=F] [caps=one] [secs=S 6 {_number(height - TOP)}] [pos={pos}] [grid=C {count} 1 {STUD_PITCH} 0]"]


def _body_height(box):
    """The body height of a plate (8) or brick (24) with its top at y = 0, else None.

    Taller parts are left out: their cavities rarely span the whole height.
    """
    top, height = _round(box.min.y), _round(box.max.y)
    return height if top in (0, -STUD_HEIGHT) and height in (PLATE_HEIGHT, BRICK_HEIGHT) else None


def _fitting(faces, code, cells):
    """The cells a stud fits in: its circle under the cavity ceiling, and a wall around it inside the outline."""
    outline, ceiling = faces.footprint(code), faces.footprint(code, y=CEILING)
    return {
        (x, z)
        for x, z in cells
        if outline.covers(_circle(x, z, STUD_RADIUS + WALL)).all()
        # Edge cells touch the inner wall exactly, so test a hair inside the stud's circle.
        and ceiling.covers(_circle(x, z, STUD_RADIUS - 0.1)).all()
    }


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


def _receptacle_lines(cells, y):
    """SNAP_CYL lines for receptacles at ``cells`` (x, z) under a body ``y`` tall: one grid for a full rectangle, else one per row run."""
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
    line = f"0 !LDCAD SNAP_CYL [gender=F] [caps=one] [secs=R 6 {_number(y - TOP)}] [pos={pos}]"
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
