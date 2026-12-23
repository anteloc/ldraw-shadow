"""Model-weighted connection coverage, including non-candidate parts."""

import csv
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
from zipfile import ZipFile

from ldraw import load_model
from ldraw.connection_types import METADATA_SOURCES, ConnectionKind
from ldraw.errors import PartError
from ldraw.part_geometry import clear_part_geometry_cache

from ldraw_shadow.footprint import Faces
from ldraw_shadow.generator import WORKERS, is_duplo_socket, is_receptacle, is_stud
from ldraw_shadow.library import deferred, open_parts, title
from ldraw_shadow.rules import single_underside
from ldraw_shadow.wheels import is_wheel_mount


def model_usage(directory, ldraw):
    """Count each canonical part once per model, regardless of colour or quantity."""

    @lru_cache(maxsize=None)
    def canonical(code):
        seen = set()
        while code not in seen:
            seen.add(code)
            path = Path(ldraw) / "parts" / f"{code}.dat"
            if "/" in code:
                return None  # subparts and high/low resolution primitives
            if not path.is_file():
                return None if (Path(ldraw) / "p" / f"{code}.dat").is_file() else code
            name = title(path).lower()
            if not name.startswith("~moved to "):
                break
            code = name.split()[2].removesuffix(".dat")
        return code

    usage, issues = Counter(), []
    for path in sorted(Path(directory).rglob("*")):
        if path.suffix.lower() not in {".ldr", ".mpd"} or not path.is_file():
            continue
        result = load_model(path, tolerant=True)
        for diagnostic in result.diagnostics:
            # Geometry validation (e.g. scaled matrices) does not affect a part inventory.
            if str(diagnostic.code).startswith(("parse.", "io.")) or diagnostic.code in {
                "mpd.cycle",
                "mpd.duplicate_section",
                "mpd.unresolved_submodel",
            }:
                issues.append(f"{path.name} line {diagnostic.line_number}: {diagnostic.message}")
        if result.model is None:
            continue
        try:
            codes = {
                canonical(o.part_code.lower().replace("\\", "/"))
                for o in result.model.iter_occurrences(include_steps=False)
                if not any(step.model.name.lower().endswith(".dat") for step in o.path)
            }
        except PartError as error:
            issues.append(f"{path.name}: {error}")
            continue
        codes.discard(None)
        usage.update(codes)
    return usage, issues


def _start(ldraw, csl, additions, official):
    global _parts, _additions, _official
    _parts = open_parts(ldraw, [csl])
    _additions = additions
    _official = Path(official)


def _count(features):
    # A part and a shared subpart can both describe the same physical socket.
    return len(
        {
            (
                round(f.position.x, 3),
                round(f.position.y, 3),
                round(f.position.z, 3),
                tuple(round(row[1], 3) for row in f.frame.rows),
            )
            for f in features
        }
    )


def _measure(codes):
    rows = []
    faces = Faces(_parts)
    for code in codes:
        if "/" in code or not (_parts.library_root / "parts" / f"{code}.dat").is_file():
            rows.append((code, "unresolved", "", "", ""))
            continue
        try:
            g = _parts.geometry(code)
        except PartError as error:
            rows.append((code, "unresolved", "", "", str(error)))
            continue
        features = [f for f in g.connections if f.source in METADATA_SOURCES]
        duplo = g.description.lstrip("~=").startswith("Duplo ")
        studs = [f for f in features if is_stud(f) or (duplo and is_stud(f, duplo=True))]
        sockets = [f for f in features if is_receptacle(f) or (duplo and is_duplo_socket(f))]
        mounts = [f for f in features if is_wheel_mount(f) or f.kind is ConnectionKind.HINGE]
        generated = {f.connection_provenance.archive_member for f in studs + sockets + mounts} & _additions
        if generated:
            status = "generated" if f"parts/{code}.dat" in generated else "inherited"
        elif deferred(g.description):
            status = "deferred"
        elif sockets:
            status = "existing"
        elif (_official / "parts" / f"{code}.dat").is_file():
            status = "kept"
        elif any(t.up.y > 0 and t.up.x == t.up.z == 0 for t in g.receptacles) or single_underside(g, faces):
            status = "missing"
        elif studs:
            status = "studs-only"
        elif g.top_studs:
            status = "missing"
        else:
            status = "other" if features else "no-stud-evidence"
        rows.append((code, status, _count(studs), _count(sockets), g.description))
    clear_part_geometry_cache(_parts)
    return rows


def write_coverage(models, ldraw, csl, official, *, workers=WORKERS):
    usage, issues = model_usage(models, ldraw)
    directory = Path(csl).parent
    with ZipFile(csl) as archive:
        additions = {name for name in archive.namelist() if not (Path(official) / name).is_file()}
    ranked = sorted(usage, key=lambda code: (-usage[code], code))
    batches = [ranked[i : i + 32] for i in range(0, len(ranked), 32)]
    counts = Counter()
    with (directory / "coverage.tsv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, delimiter="\t", lineterminator="\n")
        writer.writerow(["code", "models", "status", "studs", "sockets", "description"])
        with ProcessPoolExecutor(workers, initializer=_start, initargs=(ldraw, csl, additions, official)) as pool:
            for rows in pool.map(_measure, batches):
                for code, status, studs, sockets, description in rows:
                    writer.writerow([code, usage[code], status, studs, sockets, description])
                    counts[status] += 1
    (directory / "model-issues.txt").write_text("".join(f"{line}\n" for line in issues))
    print(f"{len(usage)} model part codes: {directory / 'coverage.tsv'}")
    print(", ".join(f"{count} {status}" for status, count in sorted(counts.items())))
    if issues:
        print(f"{len(issues)} model diagnostics: {directory / 'model-issues.txt'}")
