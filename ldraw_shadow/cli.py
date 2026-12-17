"""ldraw-shadow: add generated shadow files to a working copy of the shadow library."""

import argparse
import sys
from datetime import date

from ldraw_shadow.library import open_parts, title
from ldraw_shadow.rules import tile_underside
from ldraw_shadow.shadow_file import render, work_copy, write

RULES = [tile_underside]


def generate(parts, code, work, *, today=None):
    """Write the shadow file for ``code`` from the first matching rule; ``None`` if none matches."""
    geometry = parts.geometry(code)
    for rule in RULES:
        if (snap_lines := rule(geometry)) is not None:
            description = title(parts.library_root / "parts" / f"{code}.dat")
            text = render(code, description, snap_lines, rule=rule.__name__, today=today or date.today())
            return write(work, code, text)
    return None


def main(argv=None):
    parser = argparse.ArgumentParser(prog="ldraw-shadow", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    gen = commands.add_parser("generate", help="generate the shadow file for one part or subpart")
    gen.add_argument("code", help="part code as in the library, e.g. 3001 or s/1751s01")
    gen.add_argument("--ldraw", default="data/ldraw", help="official LDraw library (read only)")
    gen.add_argument("--shadow", default="data/offLibShadow", help="official shadow library (read only)")
    gen.add_argument("--work", default="work/offLibShadow", help="working copy that receives new files")
    args = parser.parse_args(argv)

    work = work_copy(args.shadow, args.work)
    parts = open_parts(args.ldraw, shadows=[work])
    try:
        path = generate(parts, args.code, work)
    except FileExistsError as error:
        print(f"ldraw-shadow: {error.filename} already exists", file=sys.stderr)
        return 1
    if path is None:
        print(f"ldraw-shadow: no rule matched {args.code}", file=sys.stderr)
        return 1
    print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
