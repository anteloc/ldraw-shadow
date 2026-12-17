"""Rules that infer LDCad snap metas from a part's pyldraw3 geometry.

Each rule takes a ``PartGeometry`` and returns the ``0 !LDCAD SNAP_*`` lines
for the shadow file, or ``None`` when it cannot explain the part completely.
"""

STUD_PITCH = 20
PLATE_HEIGHT = 8
STUD_HEIGHT = 4


def tile_underside(geometry):
    """Stud receptacles under a studless, plate-high tile.

    Matches the official "~Tile N x M without Top" subparts: an 8 LDU tall box
    whose underside holds open stud tubes (``stud4``). A stud fits in each cell
    that has a tube on one of its diagonal corners, so the receptacles are the
    tubes' diagonal neighbours inside the footprint. Returns ``None`` unless the
    footprint is a rectangle and they fill its whole grid; angled or rounded ends
    and partial layouts need a rule of their own.
    """
    box = geometry.bounds
    tubes = geometry.receptacles
    if box is None or geometry.top_studs or not tubes:
        return None
    if any(tube.name != "stud4" for tube in tubes):
        return None

    size = box.size
    nx, nz = _studs(size.x), _studs(size.z)
    if _round(size.y) != PLATE_HEIGHT or nx < 2 or nz < 2 or not _rectangular(geometry):
        return None

    cx, cz = _round((box.min.x + box.max.x) / 2), _round((box.min.z + box.max.z) / 2)
    reach_x, reach_z = (nx - 1) * STUD_PITCH / 2, (nz - 1) * STUD_PITCH / 2
    inside = {(x, z) for x, z in _sockets(tubes) if abs(x - cx) <= reach_x and abs(z - cz) <= reach_z}
    grid = {
        (_round(cx - reach_x + i * STUD_PITCH), _round(cz - reach_z + k * STUD_PITCH))
        for i in range(nx)
        for k in range(nz)
    }
    if inside != grid:
        return None
    return _receptacle_lines(inside, box.max.y)


def plate_underside(geometry):
    """Stud receptacles under a plate, one under each top stud.

    The official plate shadows put a receptacle under every top stud. A plate
    is accepted only when its underside says the same: the cells diagonal to
    its open stud tubes (``stud4``) are exactly the cells under its studs. That
    follows L shapes, notches and rounded outlines, and declines jumpers,
    studless edges and parts with other receptacle primitives, such as holes.
    """
    box = geometry.bounds
    studs, tubes = geometry.top_studs, geometry.receptacles
    if box is None or not studs or not tubes or any(tube.name != "stud4" for tube in tubes):
        return None
    if (_round(box.min.y), _round(box.max.y)) != (-STUD_HEIGHT, PLATE_HEIGHT):
        return None
    if any(_round(stud.position.y) != 0 for stud in studs):
        return None
    cells = {(_round(stud.position.x), _round(stud.position.z)) for stud in studs}
    if cells != _sockets(tubes):
        return None
    return _receptacle_lines(cells, box.max.y)


def _sockets(tubes):
    """Cells a stud can enter around open tubes: each tube's four diagonal neighbours."""
    half = STUD_PITCH / 2
    return {
        (_round(tube.position.x + dx), _round(tube.position.z + dz))
        for tube in tubes
        for dx in (-half, half)
        for dz in (-half, half)
    }


def _receptacle_lines(cells, y):
    """SNAP_CYL lines for receptacles at ``cells`` (x, z): one grid for a full rectangle, else one per row run."""
    xs, zs = sorted({x for x, _ in cells}), sorted({z for _, z in cells})
    if cells == {(x, z) for x in xs for z in zs} and _evenly_spaced(xs) and _evenly_spaced(zs):
        grid = f"C {len(xs)} C {len(zs)} {STUD_PITCH} {STUD_PITCH}"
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


def _rectangular(geometry):
    """True when the part has geometry at all four XZ corners of its bounding box."""
    box = geometry.bounds
    corners = [(x, z) for x in (box.min.x, box.max.x) for z in (box.min.z, box.max.z)]
    return all(
        any(abs(p.x - x) < 0.01 and abs(p.z - z) < 0.01 for p in geometry.points)
        for x, z in corners
    )


def _studs(length):
    """Whole studs along ``length``, or 0 when it is off the stud pitch."""
    count = _round(length) / STUD_PITCH
    return int(count) if count.is_integer() else 0


def _round(value):
    return round(value, 3) + 0.0  # + 0.0 turns -0.0 into 0.0


def _number(value):
    return f"{_round(value):g}"
