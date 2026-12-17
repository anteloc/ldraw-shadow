"""Apply the rules to parts and add the shadow files they justify."""

from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from types import SimpleNamespace

from ldraw.connection_metadata import parse_ldcad_text
from ldraw.connection_types import METADATA_SOURCES, ConnectionKind
from ldraw.errors import PartError
from ldraw.part_geometry import clear_part_geometry_cache

from ldraw_shadow.library import files_using, open_parts, subfile_index, title
from ldraw_shadow.rules import tile_underside
from ldraw_shadow.shadow_file import pack, render, write

# Each rule, with the primitive a file must use (directly or through subfiles) for the rule to apply.
RULES = {tile_underside: "stud4.dat"}
WORKERS = 8  # measured 3.3x faster on 4 performance + 6 efficiency cores; 10 is no faster
CHUNK = 20  # codes per task: small enough to keep every worker busy until the end


@dataclass(frozen=True)
class Outcome:
    """What happened to one part.

    ``status`` is one of: ``written`` (new shadow file), ``agrees`` / ``disagrees``
    (the part already has authored receptacles, own or inherited, and the rule
    matches them or not), ``kept`` (an existing shadow file without them is left
    alone), ``no rule`` or ``error``.
    """

    code: str
    status: str
    rule: str | None = None
    path: Path | None = None
    detail: str = ""


@dataclass
class Report:
    outcomes: list[Outcome] = field(default_factory=list)
    inheriting: list[str] = field(default_factory=list)  # parts covered through generated subparts


def generate(parts, code, work, *, today=None):
    try:
        geometry = parts.geometry(code)
    except PartError as error:
        return Outcome(code, "error", detail=str(error))
    for rule in RULES:
        if (snap_lines := rule(geometry)) is None:
            continue
        if authored := _receptacles(f for f in geometry.connections if f.source in METADATA_SOURCES):
            proposed = _receptacles(parse_ldcad_text(code, "\n".join(snap_lines)).features)
            return Outcome(code, "agrees" if proposed == authored else "disagrees", rule.__name__)
        description = title(parts.library_root / "parts" / f"{code}.dat")
        text = render(code, description, snap_lines, rule=rule.__name__, today=today or date.today())
        try:
            path = write(work, code, text)
        except FileExistsError:
            return Outcome(code, "kept", rule.__name__)
        return Outcome(code, "written", rule.__name__, path)
    return Outcome(code, "no rule")


def candidates(ldraw_dir):
    """Subpart and part codes that use a primitive some rule needs; no rule applies to the rest."""
    index = subfile_index(ldraw_dir)
    subparts, parts = [], []
    for key in sorted(set().union(*(files_using(index, primitive) for primitive in set(RULES.values())))):
        folder, _, name = key.rpartition("/")
        if folder == "parts/s":
            subparts.append(f"s/{name.removesuffix('.dat')}")
        elif folder == "parts":
            parts.append(name.removesuffix(".dat"))
    return subparts, parts


def generate_all(ldraw_dir, work, *, subparts, parts, today=None, workers=WORKERS):
    """Subparts first, then parts, so parents see the subpart files just written.

    Worker processes read the shadow library from a ``.csl`` packed from ``work``
    before each pass, and write new files into ``work`` itself.
    """
    report = Report()
    for outcome, _ in _in_workers(ldraw_dir, work, subparts, today, frozenset(), workers):
        report.outcomes.append(outcome)
    written = frozenset(o.path.relative_to(work).as_posix() for o in report.outcomes if o.status == "written")
    for outcome, inherits in _in_workers(ldraw_dir, work, parts, today, written, workers):
        report.outcomes.append(outcome)
        if inherits:
            report.inheriting.append(outcome.code)
    return report


def _in_workers(ldraw_dir, work, codes, today, written, workers):
    if not codes:
        return []
    chunks = [codes[i : i + CHUNK] for i in range(0, len(codes), CHUNK)]
    setup = (str(ldraw_dir), str(pack(work)), str(work), today, written)
    with ProcessPoolExecutor(min(workers, len(chunks)), initializer=_start_worker, initargs=setup) as pool:
        return [result for chunk in pool.map(_work_on, chunks) for result in chunk]


_worker = None  # per-process state, set by _start_worker


def _start_worker(ldraw_dir, csl, work, today, written):
    global _worker  # noqa: PLW0603 - one library per worker process
    _worker = SimpleNamespace(parts=open_parts(ldraw_dir, shadows=[csl]), work=work, today=today, written=written, done=0)


def _work_on(codes):
    results = []
    for code in codes:
        outcome = generate(_worker.parts, code, _worker.work, today=_worker.today)
        inherits = bool(_worker.written) and outcome.status != "error" and _inherits(_worker.parts.geometry(code), _worker.written)
        results.append((outcome, inherits))
        _worker.done += 1
        if _worker.done % 200 == 0:
            # pyldraw3 keeps every expanded geometry: clearing holds a worker near 0.5 GB at no speed cost.
            clear_part_geometry_cache(_worker.parts)
    return results


def _receptacles(features):
    return {
        (round(f.position.x, 3), round(f.position.y, 3), round(f.position.z, 3))
        for f in features
        if f.kind is ConnectionKind.STUD_RECEPTACLE
    }


def _inherits(geometry, written):
    """Whether authored features come from one of the ``written`` shadow files (archive member names)."""
    return any(
        f.source in METADATA_SOURCES and f.connection_provenance.archive_member in written
        for f in geometry.connections
    )
