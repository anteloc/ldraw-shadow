"""Locate hinge pivots from locking fingers and paired tabs."""

from collections import defaultdict

import numpy as np
from ldraw.connection_types import METADATA_SOURCES, ConnectionKind
from ldraw.pieces import Piece

from ldraw_shadow.footprint import CLICK_PIVOTS
from ldraw_shadow.rules import _number, resolved
from ldraw_shadow.variants import printed_base

ORIENTATION = (" [ori=0 -1 0 1 0 0 0 0 1]", "", " [ori=1 0 0 0 0 1 0 -1 0]")
WINDOW_TABS = {"2-4cylo", "bump5000"}


def _finger(center, orientation, sequence, *, group=None, radius=6):
    name = f" [group={group}]" if group else ""
    pos = " ".join(map(_number, center))
    return (
        f"0 !LDCAD SNAP_FGR{name} [genderOfs=M] [seq={sequence}] [radius={radius}]"
        f" [pos={pos}]{orientation} [mirror=cor]"
    )


def _printed_hinges(code, base, faces, pivots):
    """Keep the original group and finger widths when a print shares every hinge."""

    def layout(part):
        return sorted((name, tuple(pos), tuple(frame.flat)) for name, pos, frame in faces.click_fingers(part))

    if layout(code) != layout(base):
        return None
    lines = []
    for snap in faces.parts.geometry(base).connections:
        if snap.kind is not ConnectionKind.HINGE or snap.source not in METADATA_SOURCES:
            continue
        origin = snap.connection_provenance
        filename = f"parts/{base}.dat"
        if origin.include_chain or not (
            origin.archive_member == filename or origin.path and origin.path.match(filename)
        ):
            return None
        point = snap.position
        if (point.x, point.y, point.z) not in pivots:
            return None
        lines.append(origin.command)
    return lines if len(lines) == len(pivots) else None


def click_hinge(geometry, faces):
    """Only a complete single finger or two opposing halves define a pivot."""
    inferred = [f for f in geometry.connections if f.group == "click_hinge"]
    if not inferred or not resolved(geometry):
        return None
    pivots = defaultdict(list)
    for name, position, matrix in faces.click_fingers(geometry.code):
        if not np.allclose(matrix.T @ matrix, np.eye(3), atol=1e-5):
            return None
        direction = matrix[:, 0]
        axis = int(np.argmax(abs(direction)))
        if not np.allclose(abs(direction), np.eye(3)[axis], atol=1e-5):
            return None
        center = position + CLICK_PIVOTS[name] * matrix[:, 2]
        pivots[tuple(center.round(4))].append((name, axis, np.sign(direction[axis])))
    if len(pivots) != len(inferred):
        return None
    lines = []
    for center, halves in sorted(pivots.items()):
        name, axis, sign = halves[0]
        if name == "clh15" and len(halves) == 1:
            sequence = "8"
        elif name != "clh15" and halves[1:] == [(name, axis, -sign)]:
            sequence = "5 8 5" if name == "clh14" else "4.5 8 4.5"
        else:
            return None
        lines.append(_finger(center, ORIENTATION[axis], sequence, group="lckHng"))
    if base := printed_base(geometry.code):
        return _printed_hinges(geometry.code, base, faces, pivots)
    return lines


def visor_candidate(code, description):
    return not code.startswith("s/") and description.lstrip("~").startswith("Minifig Helmet Visor ")


def visor(geometry, faces):
    """Two inward-facing tabs locate the pivot, even on mirrored visor halves."""
    if not visor_candidate(geometry.code, geometry.description) or not resolved(geometry):
        return None
    tabs = [ref for ref in faces.connector_refs(geometry.code) if ref[0] in {"bump5000", "4-8sphe"}]
    if len(tabs) != 2 or tabs[0][0] != tabs[1][0]:
        return None
    name, left, _ = tabs[0]
    right = tabs[1][1]
    if not np.array_equal(left * [-1, 1, 1], right):
        return None
    center = (left + right) / 2
    span = abs(left[0])
    wide = name == "4-8sphe" and span == 16
    if not wide and not 14.5 <= span <= 15.105:
        return None
    for _, pos, matrix in tabs:
        # Bumps project along local -Y, hemispheres along +Y.
        height = matrix[0, 1] * np.sign(pos[0])
        radius = np.linalg.norm(matrix[:, 0])
        if not np.allclose(matrix.T @ matrix, np.diag([radius**2, height**2, radius**2])):
            return None
        if name == "bump5000":
            if radius not in (1.75, 2) or not 1 <= height <= 2:
                return None
        elif wide:
            if radius != 2 or height != -1.5:
                return None
        elif radius != 1.5 or not -1.01 <= height <= -1:
            return None
    if wide:
        # The wider visor fits the ungrouped hinge on the clone trooper helmet.
        return [_finger(center, " [ori=0 1 0 -1 0 0 0 0 1]", "1 27 1", radius=1.5)]
    return [_finger(center, " [ori=0 -1 0 0 0 -1 1 0 0]", "2 28 2", group="visor", radius=2)]


def pane_candidate(description):
    return " ".join(description.split()) in {"Glass for Window 1 x 2 x 3", "Glass for Train Window 1 x 4 x 3"}


def window_pane(geometry, faces):
    """Match the two tab profiles used by the existing 1 x 2 and train window frames."""
    if not pane_candidate(geometry.description) or not resolved(geometry):
        return None
    tabs = []
    for obj in faces.parts.part(code=geometry.code).objects:
        if isinstance(obj, Piece) and obj.part.lower() in WINDOW_TABS:
            pos = np.array((obj.position.x, obj.position.y, obj.position.z))
            tabs.append((obj.part.lower(), pos, np.array(obj.matrix.rows)))
    if len(tabs) != 2 or tabs[0][0] != tabs[1][0]:
        return None
    if tabs[0][0] == "bump5000":
        (_, left, a), (_, right, b) = sorted(tabs, key=lambda tab: tab[1][0])
        if not np.array_equal(right - left, [72, 0, 0]):
            return None
        if np.array_equal(a, [[0, 2, 0], [-2, 0, 0], [0, 0, 2]]) and np.array_equal(b, a * [1, -1, 1]):
            return [_finger((left + right) / 2, ORIENTATION[0], "72", group="win-1-4-3", radius=2)]
    else:
        (_, top, a), (_, bottom, b) = sorted(tabs, key=lambda tab: tab[1][1])
        if not np.array_equal(bottom - top, [0, 59, 0]):
            return None
        # The half cylinders start on the back of the pane. The axle bisects its thickness.
        if np.array_equal(a, [[2, 0, 0], [0, 0, -2], [0, 4, 0]]) and np.array_equal(b, a * [-1, 1, -1]):
            return [_finger((top + bottom + a[:, 1]) / 2, ORIENTATION[1], "60", radius=2)]
    return None
