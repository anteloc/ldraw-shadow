"""Apply the rules to parts and add the shadow files they justify."""

from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from types import SimpleNamespace

from ldraw.connection_metadata import parse_ldcad_text
from ldraw.connection_types import METADATA_SOURCES, ConnectionRole, CylindricalProfile, SectionShape
from ldraw.errors import PartError
from ldraw.part_geometry import clear_part_geometry_cache

from ldraw_shadow.footprint import Faces
from ldraw_shadow.library import dependency_levels, files_using, open_parts, subfile_index, title
from ldraw_shadow.rules import plate_underside, receptacle_lines
from ldraw_shadow.shadow_file import pack, render, write

# Each rule, with the primitive a file must use (directly or through subfiles) for the rule to apply.
RULES = {plate_underside: "stud4.dat"}
WORKERS = 8  # measured 3.3x faster on 4 performance + 6 efficiency cores; 10 is no faster
CHUNK = 20  # most codes per task; neighbours share subparts, so a worker reuses its cache


@dataclass(frozen=True)
class Outcome:
    """What happened to one part.

    ``status`` is one of: ``written`` (new shadow file, holding only what the part
    does not inherit); ``agrees``, ``partial`` or ``disagrees`` when the part
    already has authored receptacles, own or inherited (the rule proposes exactly
    them, only some of them, or some that are not there and cannot be added
    because the part has its own shadow file); ``kept`` (an existing shadow file
    without them is left alone); ``no rule``; ``error``.
    """

    code: str
    status: str
    rule: str | None = None
    path: Path | None = None
    detail: str = ""


@dataclass
class Report:
    outcomes: list[Outcome] = field(default_factory=list)
    inheriting: list[str] = field(default_factory=list)  # files covered through generated files they use


def generate(parts, code, work, *, today=None, faces=None):
    try:
        geometry = parts.geometry(code)
    except PartError as error:
        return Outcome(code, "error", detail=str(error))
    faces = faces or Faces(parts)
    for rule in RULES:
        if (snap_lines := rule(geometry, faces)) is None:
            continue
        authored = receptacle_positions(f for f in geometry.connections if f.source in METADATA_SOURCES)
        proposed = receptacle_positions(parse_ldcad_text(code, "\n".join(snap_lines)).features)
        if authored and not authored < proposed:
            status = "agrees" if proposed == authored else "partial" if proposed < authored else "disagrees"
            return Outcome(code, status, rule.__name__)
        if authored:
            # It inherits only some of them: add the cells only this file sees, such as
            # a tube of its own on the seam between two halves it is built from.
            snap_lines = receptacle_lines(proposed - authored)
        text = render(code, title(parts.library_root / "parts" / f"{code}.dat"), snap_lines, rule=rule.__name__, today=today or date.today())
        try:
            path = write(work, code, text)
        except FileExistsError:  # its own shadow file: leave it alone
            return Outcome(code, "disagrees" if authored else "kept", rule.__name__)
        return Outcome(code, "written", rule.__name__, path)
    return Outcome(code, "no rule")


def candidates(ldraw_dir):
    """Subpart and part codes some rule may apply to, in dependency levels.

    Only files that use a primitive some rule needs can match. Each level only
    uses files of earlier levels, so running them in order lets every file see
    the shadow files just written for the subparts and parts it uses.
    """
    index = subfile_index(ldraw_dir)
    keys = {k for k in set().union(*(files_using(index, p) for p in set(RULES.values()))) if k.startswith("parts/")}
    return [[key.removeprefix("parts/").removesuffix(".dat") for key in level] for level in dependency_levels(index, keys)]


def generate_all(ldraw_dir, work, *, levels, today=None, workers=WORKERS):
    """Run each level of codes in turn, as ``candidates`` gives them.

    One pool of worker processes serves every level. Before each level the
    working copy is packed into a ``.csl``, which the workers read (pyldraw3
    reads it far faster than the folder); new files go into ``work`` itself.
    """
    report = Report()
    written = frozenset()
    with ProcessPoolExecutor(workers) as pool:
        for number, codes in enumerate(levels):
            level = _Level(number, str(ldraw_dir), str(pack(work)), str(work), today, written)
            size = max(1, min(CHUNK, len(codes) // (workers * 4)))  # small levels still spread over all workers
            chunks = [codes[i : i + size] for i in range(0, len(codes), size)]
            for results in pool.map(_work_on, [level] * len(chunks), chunks):
                for outcome, inherits in results:
                    report.outcomes.append(outcome)
                    if inherits:
                        report.inheriting.append(outcome.code)
            written |= {o.path.relative_to(work).as_posix() for o in report.outcomes if o.status == "written"}
    return report


@dataclass(frozen=True)
class _Level:
    """What a worker needs to process one level's codes."""

    number: int
    ldraw_dir: str
    csl: str
    work: str
    today: date | None
    written: frozenset


_worker = None  # per process: the library opened for the level being processed


def _work_on(level, codes):
    global _worker  # noqa: PLW0603 - one library per worker process
    if _worker is None or _worker.number != level.number:
        # A new level brings a new .csl holding the files written so far.
        parts = open_parts(level.ldraw_dir, shadows=[level.csl])
        _worker = SimpleNamespace(number=level.number, parts=parts, faces=Faces(parts), done=0)
    results = []
    for code in codes:
        outcome = generate(_worker.parts, code, level.work, today=level.today, faces=_worker.faces)
        inherits = bool(level.written) and outcome.status != "error" and _inherits(_worker.parts.geometry(code), level.written)
        results.append((outcome, inherits))
        _worker.done += 1
        if _worker.done % 50 == 0:
            # pyldraw3 keeps every expanded geometry. Clearing every 50 parts bounds each worker's memory;
            # every 200 let heavy parts (train bases, baseplates) push 8 workers into swapping.
            clear_part_geometry_cache(_worker.parts)
            _worker.faces = Faces(_worker.parts)
    return results


def receptacle_positions(features):
    """Positions of stud-sized female cylinders: round or square, radius 6, not centered.

    Judged by shape, not by pyldraw3's kind: it files brick undersides and stud-sized
    through-holes under pin holes.
    """
    return {
        (round(f.position.x, 3), round(f.position.y, 3), round(f.position.z, 3))
        for f in features
        if f.role is ConnectionRole.FEMALE
        and isinstance(f.profile, CylindricalProfile)
        and not f.profile.centered
        and f.profile.sections
        and all(s.shape in (SectionShape.ROUND, SectionShape.SQUARE) and abs(s.radius - 6) < 1e-6 for s in f.profile.sections)
    }


def _inherits(geometry, written):
    """Whether authored features come from one of the ``written`` shadow files (archive member names)."""
    return any(
        f.source in METADATA_SOURCES and f.connection_provenance.archive_member in written
        for f in geometry.connections
    )
