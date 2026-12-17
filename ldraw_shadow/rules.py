"""Rules that infer LDCad snap metas from a part's pyldraw3 geometry.

Each rule takes a ``PartGeometry`` and returns the ``0 !LDCAD SNAP_*`` lines
for the shadow file, or ``None`` when it cannot explain the part completely.
"""

STUD_PITCH = 20
PLATE_HEIGHT = 8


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
    sockets = {
        (_round(tube.position.x + dx), _round(tube.position.z + dz))
        for tube in tubes
        for dx in (-STUD_PITCH / 2, STUD_PITCH / 2)
        for dz in (-STUD_PITCH / 2, STUD_PITCH / 2)
    }
    inside = {(x, z) for x, z in sockets if abs(x - cx) <= reach_x and abs(z - cz) <= reach_z}
    grid = {
        (_round(cx - reach_x + i * STUD_PITCH), _round(cz - reach_z + k * STUD_PITCH))
        for i in range(nx)
        for k in range(nz)
    }
    if inside != grid:
        return None

    pos = " ".join(_number(v) for v in (cx, box.max.y, cz))
    return [
        f"0 !LDCAD SNAP_CYL [gender=F] [caps=one] [secs=R 6 4] [pos={pos}] [grid=C {nx} C {nz} {STUD_PITCH} {STUD_PITCH}]"
    ]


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
