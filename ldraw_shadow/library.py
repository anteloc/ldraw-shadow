"""Open the LDraw library with pyldraw3 without writing into it."""

import hashlib
import os
from contextlib import suppress
from pathlib import Path

from ldraw.parts import Parts

CACHE = Path(__file__).resolve().parents[1] / ".cache"
FOLDERS = ("parts", "parts/s", "p", "p/48", "p/8")


def open_parts(ldraw_dir, shadows=()):
    """Return pyldraw3 Parts for ``ldraw_dir`` with the given shadow libraries.

    pyldraw3 wants a ``parts.lst`` beside ``parts/`` and ``p/``. The official
    library ships without one and must stay untouched, so we build a
    read-through view in ``.cache/``: symlinks plus a generated ``parts.lst``.
    Safe to call from several processes at once.
    """
    ldraw_dir = Path(ldraw_dir).resolve()
    view = CACHE / ("ldraw-" + hashlib.sha256(str(ldraw_dir).encode()).hexdigest()[:12])
    view.mkdir(parents=True, exist_ok=True)
    for name in ("parts", "p", "LDConfig.ldr"):
        with suppress(FileExistsError):
            (view / name).symlink_to(ldraw_dir / name)

    index = view / "parts.lst"
    if not index.exists() or index.stat().st_mtime < (ldraw_dir / "parts").stat().st_mtime:
        partial = index.with_name(f"parts.lst.{os.getpid()}")
        partial.write_text(
            "".join(f"{path.name} {title(path)}\n" for path in sorted((ldraw_dir / "parts").glob("*.dat")))
        )
        partial.replace(index)

    parts = Parts(index)
    for shadow in shadows:
        parts.add_connection_shadow(shadow)
    return parts


def title(path):
    """An LDraw file's description: its first line, spacing kept as written."""
    with path.open(encoding="utf-8-sig", errors="replace") as f:
        return next(f, "0").strip().removeprefix("0").strip()


def subfile_index(ldraw_dir):
    """Every library file's subfile references, read straight from its type 1 lines.

    ``{"parts/s/1751s01.dat": ["stug4-3x3.dat", "box5.dat", ...], ...}``, all
    lowercase like the library's file names. Takes ~10 s for the whole library;
    pyldraw3's ``references_for(recursive=True)`` would take ~16 minutes.
    """
    root = Path(ldraw_dir)
    index = {}
    for folder in FOLDERS:
        for path in (root / folder).glob("*.dat"):
            with path.open("rb") as f:
                index[f"{folder}/{path.name}"] = [
                    tokens[14].strip().decode("latin-1").replace("\\", "/").lower()
                    for line in f
                    if line.lstrip()[:2] in (b"1 ", b"1\t") and len(tokens := line.split(maxsplit=14)) == 15
                ]
    return index


def files_using(index, primitives):
    """Keys of ``index`` whose subfile tree contains one of ``primitives``, e.g. ``{"stud4.dat"}``."""
    known = {}

    def uses(key):
        if key not in known:
            known[key] = False  # guards against reference cycles
            known[key] = any(ref in primitives or uses(resolve(index, ref)) for ref in index.get(key, ()))
        return known[key]

    return {key for key in index if uses(key)}


def descendants(index, keys):
    """Every file the ``keys`` use, directly or through other subfiles."""
    found, todo = set(), list(keys)
    while todo:
        for ref in index.get(todo.pop(), ()):
            if (child := resolve(index, ref)) and child not in found:
                found.add(child)
                todo.append(child)
    return found


def dependency_levels(index, keys):
    """``keys`` grouped so each group only uses keys of earlier groups, as subfiles.

    Level 0 uses none of the other keys; level n uses some of level n - 1.
    """
    depth = {}

    def level(key):
        if key not in depth:
            depth[key] = 0  # guards against reference cycles
            # Unselected intermediates pass through sockets from selected descendants.
            children = {child for ref in index.get(key, ()) if (child := resolve(index, ref))}
            depth[key] = max((level(child) + (child in keys) for child in children), default=0)
        return depth[key]

    levels = {}
    for key in sorted(keys):
        levels.setdefault(level(key), []).append(key)
    return [levels[n] for n in sorted(levels)]


def resolve(index, reference):
    """Library key of a subfile reference: parts first, then primitives, as LDraw searches."""
    return next((key for base in ("parts", "p") if (key := f"{base}/{reference}") in index), None)


def deferred(description):
    family = description.lstrip("~=").lower().split(maxsplit=1)
    return bool(family and family[0] in {"minifig", "train", "electric", "animal", "motor"})
