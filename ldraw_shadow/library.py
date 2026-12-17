"""Open the LDraw library with pyldraw3 without writing into it."""

import hashlib
from pathlib import Path

from ldraw.parts import Parts

CACHE = Path(__file__).resolve().parents[1] / ".cache"


def open_parts(ldraw_dir, shadows=()):
    """Return pyldraw3 Parts for ``ldraw_dir`` with the given shadow libraries.

    pyldraw3 wants a ``parts.lst`` beside ``parts/`` and ``p/``. The official
    library ships without one and must stay untouched, so we build a
    read-through view in ``.cache/``: symlinks plus a generated ``parts.lst``.
    """
    ldraw_dir = Path(ldraw_dir).resolve()
    view = CACHE / ("ldraw-" + hashlib.sha256(str(ldraw_dir).encode()).hexdigest()[:12])
    view.mkdir(parents=True, exist_ok=True)
    for name in ("parts", "p", "LDConfig.ldr"):
        link = view / name
        if not link.is_symlink():
            link.symlink_to(ldraw_dir / name)

    index = view / "parts.lst"
    if not index.exists() or index.stat().st_mtime < (ldraw_dir / "parts").stat().st_mtime:
        index.write_text("".join(f"{path.name} {title(path)}\n" for path in sorted((ldraw_dir / "parts").glob("*.dat"))))

    parts = Parts(index)
    for shadow in shadows:
        parts.add_connection_shadow(shadow)
    return parts


def title(path):
    """An LDraw file's description: its first line, spacing kept as written."""
    with path.open(encoding="utf-8-sig", errors="replace") as f:
        return next(f, "0").strip().removeprefix("0").strip()
