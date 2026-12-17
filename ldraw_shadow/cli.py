"""ldraw-shadow: add generated shadow files to a working copy of the shadow library."""

import argparse
import sys
import time
from collections import Counter

from ldraw_shadow.generator import candidates, generate, generate_all
from ldraw_shadow.library import open_parts
from ldraw_shadow.shadow_file import pack, work_copy


def main(argv=None):
    parser = argparse.ArgumentParser(prog="ldraw-shadow", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    gen = commands.add_parser("generate", help="generate shadow files for parts and subparts")
    target = gen.add_mutually_exclusive_group(required=True)
    target.add_argument("codes", nargs="*", default=[], metavar="CODE", help="part codes, e.g. 3001 or s/1751s01")
    target.add_argument("--all", action="store_true", help="every subpart, then every part, of the library")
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
    return 0 if all(o.status in {"written", "agrees"} for o in outcomes) else 1


def _generate_all(ldraw, work):
    start = time.monotonic()
    subparts, parts = candidates(ldraw)
    report = generate_all(ldraw, work, subparts=subparts, parts=parts)
    for outcome in report.outcomes:
        if outcome.status not in {"no rule", "agrees"}:
            print(_line(outcome))
    counts = Counter(o.status for o in report.outcomes)
    print(", ".join(f"{count} {status}" for status, count in sorted(counts.items())))
    print(f"{len(report.inheriting)} parts inherit receptacles from generated subparts")
    print(f"{len(report.outcomes)} candidate files in {time.monotonic() - start:.0f} s")
    return 1 if counts["disagrees"] else 0


def _line(outcome):
    line = f"{outcome.status}: {outcome.code}"
    if outcome.path:
        line += f" -> {outcome.path}"
    if outcome.detail:
        line += f" ({outcome.detail})"
    return line


if __name__ == "__main__":
    sys.exit(main())
