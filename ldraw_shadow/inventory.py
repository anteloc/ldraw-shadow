"""Count top-level LDraw files, physical parts and the snaps supplied by the shadow archive."""

import csv
import re
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from zipfile import ZipFile

from ldraw.connection_types import ConnectionSource
from ldraw.errors import PartError
from ldraw.part_geometry import clear_part_geometry_cache, part_connections

from ldraw_shadow.coverage import model_usage
from ldraw_shadow.generator import WORKERS, protected_files
from ldraw_shadow.library import files_using, open_parts, subfile_index


def _header(path):
    with path.open(encoding="utf-8-sig", errors="replace") as stream:
        name = next(stream, "").strip().removeprefix("0").strip()
        org = next((line.split("!LDRAW_ORG", 1)[1].strip() for line in stream if line.startswith("0 !LDRAW_ORG ")), "")
    kind = re.split(r"\s+(?:UPDATE|ORIGINAL)\b", org)[0]
    if name.lower().startswith("~moved to "):
        category = "Moved"
    elif name.startswith("=") or kind.endswith(" Alias"):
        category = "Alias"
    else:
        category = kind
    return kind, category, name


def _start(ldraw, csl):
    global _parts
    _parts = open_parts(ldraw, [csl])


def _measure(codes):
    results = []
    for code in codes:
        try:
            snaps = [f for f in part_connections(_parts, code) if f.source is ConnectionSource.LDCAD_SHADOW]
        except PartError as error:
            results.append((code, 0, "", str(error)))
            continue
        origins = sorted({f.connection_provenance.archive_member for f in snaps})
        results.append((code, len(snaps), ", ".join(origins), ""))
    clear_part_geometry_cache(_parts)
    return results


def _group(name, protected, used):
    if name.lstrip("~").startswith("Sticker "):
        return "4. Sticker"
    if protected:
        return "3. Protected by an existing shadow"
    if used is None:
        return "2. Usage not measured"
    return "1. Seen in local models" if used else "2. Outside local models"


def _summary(label, codes, own, covered, snapped):
    if not codes:
        print(f"No {label.lower()}")
        return
    for text, found in (("own file", own), ("own or referenced file", covered), ("resolved snaps", snapped)):
        n = len(codes & found)
        print(f"{label} with {text}: {n}/{len(codes)} ({n / len(codes):.2%})")


def write_inventory(ldraw, work, models=None, *, workers=WORKERS):
    """Report each top-level code once. Only ordinary parts enter the ranked backlog."""
    csl = Path(f"{work}.csl")
    directory = work.parent
    index = subfile_index(ldraw)
    protected = protected_files(index, work)
    with ZipFile(csl) as archive:
        shadows = {key.lower() for key in archive.namelist() if key.lower().endswith(".dat")}
    used = files_using(index, {key.split("/", 1)[1] for key in shadows if key in index})
    headers = {path.stem: _header(path) for path in sorted((ldraw / "parts").glob("*.dat"))}
    codes = set(headers)
    individual = {code for code, (_, category, _) in headers.items() if category == "Part"}
    own = {code for code in codes if f"parts/{code}.dat" in shadows}
    covered = own | {code for code in codes if f"parts/{code}.dat" in used}
    occurrences = Counter()
    usage, issues = model_usage(models, ldraw, occurrences=occurrences) if models else (Counter(), [])
    targets = sorted(covered)
    batches = [targets[i : i + 45] for i in range(0, len(targets), 45)]
    measurements = {}
    with ProcessPoolExecutor(
        max_workers=min(workers, len(batches) or 1), initializer=_start, initargs=(ldraw, csl)
    ) as pool:
        for batch in pool.map(_measure, batches):
            for code, count, sources, error in batch:
                measurements[code] = count, sources, error

    snapped = {code for code, (count, _, _) in measurements.items() if count}
    gaps = []
    listing = directory / "missing.tsv"
    missing = {line.partition("\t")[0] for line in listing.read_text().splitlines()} if listing.is_file() else None
    with (directory / "part-shadow-coverage.tsv").open("w", newline="", encoding="utf-8") as stream:
        out = csv.writer(stream, delimiter="\t", lineterminator="\n")
        out.writerow(
            [
                "code",
                "ldraw_org",
                "category",
                "own_shadow_file",
                "own_or_referenced_shadow_file",
                "has_shadow_snaps",
                "shadow_snap_count",
                "shadow_sources",
                "description",
                "error",
            ]
        )
        for code, (kind, category, name) in headers.items():
            count, sources, error = measurements.get(code, (0, "", ""))
            flags = ["yes" if code in group else "no" for group in (own, covered, snapped)]
            if name.startswith(("=", "+", "-", "@")):
                name = "'" + name
            out.writerow([code, kind, category, *flags, count, sources, name, error])
            if code in individual and code not in covered:
                blocked = f"parts/{code}.dat" in protected
                group = _group(name, blocked, usage[code] if models else None)
                candidate = "" if missing is None else ("yes" if code in missing else "no")
                counts = (usage[code], occurrences[code]) if models else (None, None)
                gaps.append((code, *counts, group, "yes" if blocked else "no", candidate, name))

    gaps.sort(key=lambda r: (r[3], -(r[1] or 0), -(r[2] or 0), r[0]))
    with (directory / "remaining-parts.tsv").open("w", newline="", encoding="utf-8") as stream:
        out = csv.writer(stream, delimiter="\t", lineterminator="\n")
        out.writerow(["code", "models", "occurrences", "review_group", "protected", "generator_missing", "description"])
        out.writerows(gaps)
    _summary("Individual parts", individual, own, covered, snapped)
    _summary("Top-level entries", codes, own, covered, snapped)
    print(f"Part inventory: {directory / 'part-shadow-coverage.tsv'}")
    print(f"{len(gaps)} individual parts without shadow files: {directory / 'remaining-parts.tsv'}")
    if issues:
        print(f"{len(issues)} model diagnostics")
    return int(any(error for _, _, error in measurements.values()))
