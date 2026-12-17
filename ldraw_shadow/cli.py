"""ldraw-shadow: add generated shadow files to a working copy of the shadow library."""

import argparse
import sys
import time
from collections import Counter
from pathlib import Path

from ldraw_shadow.generator import candidates, generate, generate_all
from ldraw_shadow.library import open_parts, title
from ldraw_shadow.shadow_file import pack, work_copy


def main(argv=None):
    parser = argparse.ArgumentParser(prog="ldraw-shadow", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    gen = commands.add_parser("generate", help="generate shadow files for parts and subparts")
    target = gen.add_mutually_exclusive_group(required=True)
    target.add_argument("codes", nargs="*", default=[], metavar="CODE", help="part codes, e.g. 3001 or s/1751s01")
    target.add_argument("--all", action="store_true", help="every part and subpart a rule may apply to")
    gen.add_argument("--ldraw", default="data/ldraw", help="official LDraw library (read only)")
    gen.add_argument("--shadow", default="data/offLibShadow", help="official shadow library (read only)")
    gen.add_argument("--work", default="work/offLibShadow", help="working copy that receives new files")
    args = parser.parse_args(argv)

    work = work_copy(args.shadow, args.work)
    status = _generate_all(args.ldraw, work) if args.all else _generate(args.ldraw, work, args.codes)
    pack(work)  # keeps the .csl beside the working copy in step, ready for LDCad
    return status


def _generate(ldraw, work, codes):
    parts = open_parts(ldraw, shadows=[work])
    outcomes = [generate(parts, code, work) for code in codes]
    for outcome in outcomes:
        print(_line(outcome))
    return 0 if all(o.status in {"written", "covered"} for o in outcomes) else 1


def _generate_all(ldraw, work):
    start = time.monotonic()
    report = generate_all(ldraw, work, levels=candidates(ldraw, work))
    for outcome in report.outcomes:
        if outcome.status in {"written", "kept", "error"}:
            print(_line(outcome))
    counts = Counter(o.status for o in report.outcomes)
    checked = [o.detail for o in report.outcomes if o.status == "covered" and o.rule]
    missing = [o.code for o in report.outcomes if o.status == "missing"]
    listing = Path(work).parent / "missing.tsv"
    listing.write_text("".join(f"{code}\t{title(Path(ldraw) / 'parts' / f'{code}.dat')}\n" for code in missing))
    print(", ".join(f"{count} {status}" for status, count in sorted(counts.items())))
    print(f"{len(report.inheriting)} files inherit receptacles from generated files")
    print(f"rules agree with {checked.count('agrees')} of the {len(checked)} covered files they apply to")
    print(f"{len(missing)} files still missing receptacles: {listing}")
    print(f"{len(report.outcomes)} candidate files in {time.monotonic() - start:.0f} s")
    return 1 if counts["error"] else 0


def _line(outcome):
    line = f"{outcome.status}: {outcome.code}"
    if outcome.path:
        line += f" -> {outcome.path}"
    if outcome.detail:
        line += f" ({outcome.detail})"
    return line


if __name__ == "__main__":
    sys.exit(main())
