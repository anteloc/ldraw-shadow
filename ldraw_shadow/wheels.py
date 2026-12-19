"""Centred wheel and tyre mounts evidenced by official LDraw assemblies."""

from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np
from ldraw.connection_types import ConnectionKind
from ldraw.pieces import Piece

from ldraw_shadow.footprint import Faces
from ldraw_shadow.library import open_parts
from ldraw_shadow.rules import resolved


def is_wheel_mount(feature):
    return feature.kind is ConnectionKind.GENERIC and (feature.group or "").startswith("rim_")


def _shortcuts(parts):
    # pyldraw3 indexes "with Tyre". Older shortcuts also put the colour before "Tyre".
    sources = {pair.evidence for pair in parts.tyre_rim_compatibility}
    sources.update(code for code, name in parts.by_code.items() if name.startswith("Wheel Rim ") and " Tyre " in name)
    for code in sorted(sources):
        pieces = [obj for obj in parts.part(code=code).objects if isinstance(obj, Piece)]
        if len(pieces) != 2:
            continue
        rim, tyre = pieces
        if rim.position != tyre.position or rim.matrix.rows != tyre.matrix.rows:
            continue
        rim_name = parts.by_code.get(rim.part, "")
        tyre_name = parts.by_code.get(tyre.part, "")
        if rim_name.startswith("Wheel Rim ") and tyre_name.startswith("Tyre "):
            yield rim.part, tyre.part


def _radii(triangles, planes, reduce):
    """Cut the mesh across the axle and measure the edges at each cut."""
    a = triangles.reshape(-1, 3)
    b = np.roll(triangles, -1, axis=1).reshape(-1, 3)
    low, high = np.minimum(a[:, 2], b[:, 2]), np.maximum(a[:, 2], b[:, 2])
    for z in planes:
        crosses = (low <= z) & (z < high)
        if not crosses.any():
            return
        start = a[crosses]
        delta = b[crosses] - start
        points = start + delta * ((z - start[:, 2]) / delta[:, 2])[:, None]
        yield reduce(np.hypot(points[:, 0], points[:, 1]))


def _fit(rim, tyre, faces):
    if not all(g.bounds and resolved(g) for g in (rim, tyre)):
        return None
    rim_half = min(rim.bounds.max.z, -rim.bounds.min.z)
    half = int(min(rim_half, tyre.bounds.max.z, -tyre.bounds.min.z))
    if half < 2:
        return None
    planes = np.arange(-half, half) + 0.5
    outer = list(_radii(faces.triangles(rim.code), planes, np.max))
    inner = list(_radii(faces.triangles(tyre.code), planes, np.min))
    if len(outer) != len(planes) or len(inner) != len(planes):
        return None
    gap = np.subtract(inner, outer)
    # Reject interference and require at least two close sections on each side.
    if min(gap) < -0.5 or any((side <= 0.5).sum() < 2 for side in (gap[:half], gap[half:])):
        return None
    # The bounding cylinder belongs to the rim and must be identical across its tyres.
    return round(rim.bounds.max.x, 2), round(rim_half, 2)


@lru_cache(maxsize=1)
def _pairs(root):
    parts = open_parts(root)
    faces = Faces(parts)
    pairs = []
    for rim, tyre in sorted(set(_shortcuts(parts))):
        fit = _fit(parts.geometry(rim), parts.geometry(tyre), faces)
        if fit:
            pairs.append((rim, tyre, fit))
    return pairs


def _available(work, code, line, protected):
    key = f"parts/{code}.dat"
    path = Path(work) / key
    return key not in protected and (
        not path.exists() or line in path.read_text(encoding="utf-8", errors="replace").splitlines()
    )


def wheel_mounts(ldraw, work, protected):
    """One group per rim avoids implying compatibility between unrelated wheel sizes."""
    mounts = defaultdict(set)
    for rim, tyre, (radius, half) in _pairs(Path(ldraw).resolve()):
        pair = {
            code: f"0 !LDCAD SNAP_GEN [group=rim_{rim}] [gender={gender}] "
            f"[bounding=cyl {radius:g} {half:g}] [ori=1 0 0 0 0 -1 0 1 0] [mirror=cor]"
            for code, gender in ((rim, "M"), (tyre, "F"))
        }
        if all(_available(work, code, line, protected) for code, line in pair.items()):
            for code, line in pair.items():
                mounts[code].add(line)
    return {code: sorted(lines) for code, lines in mounts.items()}
