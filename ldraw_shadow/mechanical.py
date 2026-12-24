"""Measure mechanical connections and minifigure accessories in part coordinates."""

import numpy as np
from ldraw.parts import PartReferenceKind
from ldraw.pieces import Piece

from ldraw_shadow.footprint import Footprint
from ldraw_shadow.rules import _circle, _number, resolved

# LDCad cylinders run along local -Y. Keep a right-handed frame for each axis.
ORIENTATION = {
    (0, -1, 0): "",
    (0, 1, 0): "1 0 0 0 -1 0 0 0 -1",
    (1, 0, 0): "0 -1 0 1 0 0 0 0 1",
    (-1, 0, 0): "0 1 0 -1 0 0 0 0 1",
    (0, 0, 1): "1 0 0 0 0 1 0 -1 0",
    (0, 0, -1): "1 0 0 0 0 -1 0 1 0",
}
OPEN_CYLINDERS = {"4-4cyli", "4-4cylo"}
CYLINDERS = OPEN_CYLINDERS | {"4-4cylc"}
ACCESSORIES = ("Minifig ", "Figure Friends ", "Plant Flower ", "Animal Antlers ", "Rock Infinity Stone")


def handheld(description):
    return (
        description.startswith(
            (
                "Minifig Tool ",
                "Minifig Food ",
                "Minifig Weapon ",
                "Minifig Sword ",
                "Minifig Blade ",
                "Minifig Magic Wand ",
                "Fabuland ",
            )
        )
        or " Bar " in f" {description} "
    )


def mechanical_candidate(description, refs, path):
    if description.startswith("~Exhaust Pipe with Pin - Pin"):
        return True
    if description.lstrip("~").startswith("Minifig ") and b"!CATEGORY Minifig Neckwear" in path.read_bytes():
        return True
    if description.startswith(("~", "=")):
        return False
    return (
        "peghole.dat" in refs
        or "axleend2.dat" in refs
        or "axl5end.dat" in refs
        or (
            description.startswith(ACCESSORIES)
            and ("4-4cylc.dat" in refs or ("4-4cyli.dat" in refs and "4-4disc.dat" in refs))
        )
        or (
            (handheld(description) or "Peghole" in description or "Pinhole" in description)
            and any(f"{name}.dat" in refs for name in CYLINDERS)
        )
    )


def _cylinder(gender, sections, pos, axis, caps="none", *, slide=True):
    ori = ORIENTATION[tuple(axis)]
    point = " ".join(map(_number, pos))
    return (
        f"0 !LDCAD SNAP_CYL [gender={gender}] [caps={caps}] [secs={sections}]"
        + (" [center=true]" if caps != "one" else "")
        + (" [slide=true]" if slide else "")
        + f" [pos={point}]"
        + (f" [ori={ori}]" if ori else "")
    )


def _refs(part):
    for obj in part.objects:
        if isinstance(obj, Piece):
            yield (
                obj.part.lower(),
                np.array((obj.position.x, obj.position.y, obj.position.z)),
                np.array(obj.matrix.rows),
            )


def znap(geometry, faces):
    """Seat Znap studs in beam ends, independently of inherited Technic holes."""
    if not geometry.description.startswith("Znap ") or not resolved(geometry):
        return None
    # Shortcuts inherit their connectors from the individual parts.
    if any(ref.kind is PartReferenceKind.PART for ref in faces.parts.references_for(geometry.code)):
        return None
    lines = []
    for name, pos, matrix in faces.connector_refs(geometry.code):
        # A stud extends 13 LDU from its shoulder. A beam end starts 5 LDU inside it.
        if name == "zstud":
            gender, axis, distance = "M", -matrix[:, 1], 6.5
        elif name == "znap6":
            gender, axis, distance = "F", matrix[:, 2], 1.5
        else:
            continue
        ori = ORIENTATION.get(tuple(axis))
        if ori is None or not np.allclose(matrix.T @ matrix, np.eye(3)):
            return None
        center = " ".join(map(_number, pos + distance * axis))
        lines.append(
            f"0 !LDCAD SNAP_GEN [group=znap] [gender={gender}] [bounding=box 6 6.5 6] [pos={center}]"
            + (f" [ori={ori}]" if ori else "")
            + " [mirror=cor]"
        )
    return lines if lines and len(set(lines)) == len(lines) else None


def _axis(matrix, radius):
    length = np.linalg.norm(matrix[:, 1])
    if not length or tuple(matrix[:, 1] / length) not in ORIENTATION:
        return None
    if not np.allclose(matrix.T @ matrix, np.diag([radius**2, length**2, radius**2]), atol=0.0001):
        return None
    return matrix[:, 1] / length


def _axle_hole(code, faces):
    # A single tooth can be just half of a mirrored hub.
    teeth = [(p, m) for name, p, m in faces.connector_refs(code) if name == "axlehol6"]
    if len(teeth) not in (2, 4):
        return None
    start, frame = teeth[0]
    axis = _axis(frame, 1)
    if axis is None or np.linalg.norm(frame[:, 1]) != 20:
        return None
    corners = set()
    for pos, matrix in teeth:
        if _axis(matrix, 1) is None or not np.allclose(pos, start) or not np.allclose(matrix[:, 1], frame[:, 1]):
            return None
        corner = matrix[:, 0] + matrix[:, 2]
        if not np.allclose(abs(corner), 1 - abs(axis), atol=0.0001):
            return None
        corners.add(tuple(np.sign(corner)))
    if len(corners) != len(teeth) or not np.all(np.sum(list(corners), axis=0) == 0):
        return None
    return [_cylinder("F", "A 6 20", start + 10 * axis, axis)]


def _axle_ends(refs):
    lines = []
    for name, base, matrix in refs:
        if name not in {"axlehol8", "axl5hol8"}:
            continue
        axis = _axis(matrix, 1)
        if axis is None:
            continue
        if name == "axl5hol8" and np.linalg.norm(matrix[:, 1]) == 20:
            # The rounded bore can be drawn from either end. Locate its mouth and floor independently.
            for mouth, direction in ((base, axis), (base + matrix[:, 1], -axis)):
                if any(
                    n == "axl5ho10" and np.allclose(p, mouth) and np.allclose(m[:, 1], direction) for n, p, m in refs
                ) and any(n == "axl5end" and np.allclose(p, mouth + 20 * direction) for n, p, _ in refs):
                    lines.append(_cylinder("F", "A 6 20", mouth, direction, "one"))
        # The axle end completes the last 2.5 LDU of a one-module shaft.
        if (
            name == "axlehol8"
            and np.linalg.norm(matrix[:, 1]) == 17.5
            and any(
                n == "axleend2" and np.allclose(p, base + 20 * axis) and np.array_equal(m[:, 1], -axis)
                for n, p, m in refs
            )
        ):
            lines.append(_cylinder("M", "A 6 20", base, axis, "one"))
    return lines or None


def _exhaust_pin(refs):
    # A full barrel splits into two spring fingers, each with a wider lip.
    def count(name, y, length, radius):
        return sum(
            n == name
            and np.array_equal(p, [0, y, 0])
            and np.array_equal(m[:, 1], [0, length, 0])
            and np.allclose(np.linalg.norm(m[:, [0, 2]], axis=0), radius, atol=0.001)
            for n, p, m in refs
        )

    if count("4-4cyli", 0, -11.5, 6) == 1 and count("3-8cyli", -18, 6.5, 6) == 2 and count("3-8cyli", -20, 2, 6.5) == 2:
        return [_cylinder("M", "R 6 18 _L 6.25 2", (0, 0, 0), (0, -1, 0), "one", slide=False)]
    return None


def _pin_holes(description, refs):
    ends = {
        (tuple(pos), tuple(m[:, 1])) for name, pos, m in refs if name == "peghole" and np.allclose(m.T @ m, np.eye(3))
    }
    discs = {tuple(p) for name, p, m in refs if name == "4-4disc" and _axis(m, 8) is not None}
    lines = []
    for name, start, matrix in refs:
        if name not in OPEN_CYLINDERS:
            continue
        axis = _axis(matrix, 6)
        length = np.linalg.norm(matrix[:, 1])
        if axis is None or length not in (6, 16):
            continue
        centre = start + matrix[:, 1] / 2
        a, b = tuple(start - 2 * axis), tuple(start + (length + 2) * axis)
        if (a, tuple(axis)) in ends and (b, tuple(-axis)) in ends:
            section = f"R 8 2 R 6 {length:g} R 8 2"
            if a in discs and b in discs:
                continue
            if a in discs:
                lines.append(_cylinder("F", section, b, -axis, "one"))
            elif b in discs:
                lines.append(_cylinder("F", section, a, axis, "one"))
            else:
                lines.append(_cylinder("F", section, centre, axis))
        elif (
            not ends and length == 16 and np.all(centre == 0) and ("Peghole" in description or "Pinhole" in description)
        ):
            lines.append(_cylinder("F", "R 6 16", centre, axis))
    return lines or None


def _handle(code, refs, faces):
    grips = [
        (p, m) for name, p, m in refs if name in CYLINDERS and np.linalg.norm(m[:, 1]) >= 10 and _axis(m, 4) is not None
    ]
    if len(grips) != 1:
        return None
    start, matrix = grips[0]
    axis = _axis(matrix, 4)
    length = np.linalg.norm(matrix[:, 1])
    end = start + matrix[:, 1]
    points = faces.triangles(code).reshape(-1, 3) - start
    along = points @ axis
    radius = np.linalg.norm(points - along[:, None] * axis, axis=1)
    # Reject sleeves, internal bores and obstructions in the clip's path.
    inside = (along > 0.01) & (along < length - 0.01)
    if np.any(inside & (radius < 8)):
        return None
    if any(
        n in CYLINDERS and np.allclose(m[:, 1], matrix[:, 1]) and np.allclose(p, start) and not np.allclose(m, matrix)
        for n, p, m in refs
    ):
        return None
    section = f"R 4 {_number(length)}"
    for tip, base, direction in ((start, end, -axis), (end, start, axis)):
        if any(
            np.allclose(p, tip)
            and (
                (name in {"4-4disc", "4-4cylc", "4-8sphe"} and _axis(m, 4) is not None)
                or (name == "4-4con2" and _axis(m, 4 / 3) is not None and m[:, 1] @ direction > 0)
                or (name == "4-4ring1" and _axis(m, 2) is not None)
            )
            for name, p, m in refs
        ):
            return [_cylinder("M", section, base, direction, "one")]
    return [_cylinder("M", section, (start + end) / 2, axis, "two")]


def _accessory_pin(refs):
    # A closed cylinder's disc is at its origin. Some files put the origin at the pin tip.
    pins = []
    for name, tip, matrix in refs:
        if name not in {"4-4cylc", "4-4cyli"}:
            continue
        # Some Friends accessories model the clearance on the nominal radius-2 pin.
        radius = 1.875 if np.isclose(np.linalg.norm(matrix[:, 0]), 1.875) else 2
        if _axis(matrix, radius) is None:
            continue
        length = -matrix[1, 1]
        base = tip + matrix[:, 1]
        if not 5 <= length <= 6.5 or not (np.allclose(base, 0) or np.allclose(tip, 0)):
            continue
        if name == "4-4cyli" and not any(
            n == "4-4disc" and np.allclose(pos, tip) and np.array_equal(_axis(m, radius), [0, -1, 0])
            for n, pos, m in refs
        ):
            continue
        pins.append(_cylinder("M", f"R 2 {_number(length)}", base, (0, 1, 0), "one", slide=False))
    return pins if len(pins) == 1 else None


def _surrounds_axis(vertices, level):
    # Neckwear can have a notch for the back strap. Require support on at least three sides.
    rim = vertices[abs(vertices[:, 1] - level) < 0.15]
    if not len(rim):
        return False
    angles = np.sort(np.arctan2(rim[:, 2], rim[:, 0]))
    return np.diff(angles, append=angles[0] + 2 * np.pi).max() <= np.pi / 2 + 1e-6


def _neckwear(triangles):
    radii = np.hypot(triangles[:, :, 0], triangles[:, :, 2])
    y = triangles[:, :, 1]
    # The torso post has radius 6. The bottom of a minifigure head has radius 8 and is 3 LDU high.
    for radius, limit in ((6, 5), (8, 3)):
        walls = triangles[
            (radii.min(axis=1) >= radius - 0.1)
            & (radii.max(axis=1) <= radius + 0.55)
            & (abs(y.max(axis=1)) < 0.15)
            & (y.min(axis=1) <= -1.6)
            & (y.min(axis=1) >= -limit)
        ]
        if not len(walls):
            continue
        tops = walls[:, :, 1].min(axis=1)
        top = np.median(tops)
        vertices = walls[abs(tops - top) < 0.1].reshape(-1, 3)
        if not (_surrounds_axis(vertices, 0) and _surrounds_axis(vertices, top)):
            continue
        if radius == 6:
            # A rounded collar can rise above the bore into the head's radius-8 base.
            top = y[radii < 7.9].min(initial=top)
            if top < -limit:
                return None
        opening = Footprint(triangles[(y.min(axis=1) <= 0.1) & (y.max(axis=1) >= top - 0.1)])
        if opening.covers(_circle(0, 0, radius - 0.4)).any():
            return None
        if radius == 8:
            # The straight sides of the head reach radius 13 above the rounded chin.
            samples = np.vstack((triangles.reshape(-1, 3), triangles.mean(axis=1)))
            cheek = samples[(samples[:, 1] <= -7) & (samples[:, 1] >= -17)]
            if np.any(np.hypot(cheek[:, 0], cheek[:, 2]) < 12.5):
                return None
        return [f"0 !LDCAD SNAP_CYL [gender=F] [caps=none] [secs=R {radius} {_number(-top)}]"]
    return None


def mechanical(geometry, faces):
    description = geometry.description
    if not resolved(geometry):
        return None
    code = geometry.code
    part = faces.parts.part(code=code)
    if part.category == "Minifig Neckwear" and description.lstrip("~").startswith("Minifig "):
        return _neckwear(faces.triangles(code))
    refs = list(_refs(part))
    if description.startswith("~Exhaust Pipe with Pin - Pin"):
        return _exhaust_pin(refs)
    if description.startswith(("~", "=")):
        return None
    if any(n == "axlehol6" for n, _, _ in refs) or description.startswith(("Wheel Rim ", "Technic Gear ")):
        if lines := _axle_hole(code, faces):
            return lines
    if lines := _axle_ends(refs) or _pin_holes(description, refs):
        return lines
    if description.startswith(ACCESSORIES) and (lines := _accessory_pin(refs)):
        return lines
    if handheld(description):
        return _handle(code, refs, faces)
    return None
