---
name: ldraw-file-format
description: 'Core concepts of the LDraw file format (LDR, DAT, MPD): text encoding, one command per line, line types 0-5, the right-handed coordinate system with -Y up, and LDraw Units (LDU). Use when reading, parsing, writing, validating or generating LDraw files, or when a request mentions .ldr, .dat, .mpd, LDU, LEGO part or model files, or LDraw line types, and you need to know which subskill covers the details.'
---

# LDraw File Format

The LDraw file format describes LEGO® bricks and models as plain text. This skill gives the facts every LDraw task relies on: how a file is encoded and tokenised, the coordinate system, the unit of measure, and the six line types. Open a subskill for the details of geometry, colours or META commands.

The spec is LDraw.org's ratified *LDraw File Format Specification*, revision 1.0.2 (29-Apr-2012), which consolidates James Jessiman's original format (1995) with later additions.

## Files

| Topic | Rule |
| --- | --- |
| Content | Text only. |
| Encoding | UTF-8, **no BOM**. Software may reject a file that has one. |
| Extension | `.ldr` (default), `.dat` or `.mpd`. |
| File name | Up to 255 characters including extension. The DOS 8.3 limit is gone. Avoid `&`, `#`, `|`, `?`. |
| Line ending | Write `<CR><LF>`. The final line may omit it. Readers should also accept a bare `<LF>`. |

Reading files that are not valid UTF-8: the spec recommends trying the Windows code page for the current language, or else Windows Code Page 1252, because much deployed software does not write UTF-8.

## Parsing model

1. One command per line. There is no line length limit.
2. A command is optional leading whitespace, then whitespace-delimited tokens. Whitespace is spaces (#32), tabs (#9), or a mix.
3. A line that is empty or only whitespace has no effect.
4. The first token of a non-empty line must be an integer **line type** (0-5). It selects the rules for the rest of the line.
5. If the line type is not valid, ignore the line.
6. Some commands end with free-form trailing data (a comment, a file name). Do not tokenise it: treat it as one unit.

```python
def parse_line(line: str):
    tokens = line.split()
    if not tokens:
        return None                      # blank line: no effect
    try:
        line_type = int(tokens[0])
    except ValueError:
        return None                      # not a valid line type: ignore
    if line_type not in range(6):
        return None
    return line_type, tokens[1:]         # per-type rules: see the subskills
```

Sub-file names (line type 1) and comments (line type 0) keep internal whitespace, so split those with a bounded split, as the subskills describe.

## Line types

The line type is the first number on the line.

| Type | Meaning | Format after the type | Subskill |
| --- | --- | --- | --- |
| 0 | Comment or META command | `// <comment>` or `!<COMMAND> <params>` | [meta-commands](meta-commands/SKILL.md) |
| 1 | Sub-file reference | `<colour> x y z a b c d e f g h i <file>` | [line-types](line-types/SKILL.md) |
| 2 | Line | `<colour> x1 y1 z1 x2 y2 z2` | [line-types](line-types/SKILL.md) |
| 3 | Triangle | `<colour> x1 y1 z1 x2 y2 z2 x3 y3 z3` | [line-types](line-types/SKILL.md) |
| 4 | Quadrilateral | `<colour> x1 y1 z1 … x4 y4 z4` | [line-types](line-types/SKILL.md) |
| 5 | Optional line | `<colour> x1 y1 z1 x2 y2 z2 x3 y3 z3 x4 y4 z4` | [line-types](line-types/SKILL.md) |

If the first line of a file is a line type 0, the rest of that line is the file title, even when it looks like a META command.

## Coordinate system

LDraw uses a **right-handed** coordinate system where **-Y is up**. Gravity points along +Y, so a part resting on the floor sits at a larger Y than the part above it. Convert axes when exchanging data with a Y-up tool.

## Units: LDU

All dimensions are in LDraw Units (LDU).

| Real part feature | LDU |
| --- | --- |
| 1 brick width/depth | 20 |
| 1 brick height | 24 |
| 1 plate height | 8 |
| 1 stud diameter | 12 |
| 1 stud height | 4 |

Real-world approximations: 1 LDU = 1/64 in = 0.4 mm. These are **approximations only**. Use them for small details. Measure large areas in whole brick and plate multiples, and convert only the left-over with the approximation. Verify key points against real parts.

## Colours in one paragraph

Every line type 1-5 carries a colour number. `16` means "inherit the colour of the line that referenced this file" and `24` means "the complement (edge) colour of that colour". Both numbers are reserved. For the full rules, direct RGB colours and blended colours, open [colours](colours/SKILL.md).

## Which subskill for which task

| Task | Open |
| --- | --- |
| Parse or write parts, sub-file references, triangles, quads, edge lines; apply a transformation matrix | [line-types](line-types/SKILL.md) |
| Resolve a colour code, inherit colours into sub-files, decode `0x2RRGGBB` or blended colours | [colours](colours/SKILL.md) |
| Handle comments, `STEP`, headers, the file type line, MPD or BFC pointers, new META commands | [meta-commands](meta-commands/SKILL.md) |

## Limits of this skill

The spec page links to separate LDraw.org documents that are **not** part of this skill: the Official Library Header Specification, the Colour Definition (`!COLOUR`) extension, the CATEGORY and KEYWORDS extension, the MPD extension and the BFC extension. The subskills only point to them. Fetch the linked page before implementing any of those.

## Coding Golden Rules (MANDATORY)

Always honour these when writing code:

- **KISS:** do **NOT** write **overcomplicated** code!
- **Principle of Least Surprise:** do **NOT** surprise other code readers!
- Make code **intuitive:**
    - So **familiar** it's easy to **learn**.
    - So **simple** it's easy to **understand**.
    - So **idiomatic** it's easy to **read and write**.
    - So **self-explanatory** that **code documentation** is mostly **code itself**.
    - So **lean** there is **just what's needed**, no more no less.
- **Add code comments** for other agents to follow:
    - **ONLY** when strictly required, i.e. when code itself would't be enough.
    - **Helpful** for **understanding the codebase.**
    - **Useful** to resume work by other agents.
    - **Same intuitiveness principles** as for code.

## Subskills

Read the one that matches your task:

- [line-types](line-types/SKILL.md): Syntax and semantics of LDraw line types 1-5: sub-file reference with 3x3 transformation matrix (1 colour x y z a b c d e f g h i file), line (2), triangle (3), quadrilateral (4) and optional line (5), plus sub-file lookup paths and polygon rules. Use when parsing or emitting geometry or part references, applying transformation matrices, checking quad winding and planarity, or implementing optional-line (control point) visibility.
- [colours](colours/SKILL.md): How LDraw colour numbers work: main colour 16, complement/edge colour 24, ldconfig.ldr colour definitions, direct RGB colours (0x2RRGGBB) and obsolete blended (dithered) colours with their n1/n2 formulas and base RGB table. Use when resolving a colour code, inheriting colours through sub-file references, decoding direct or blended colours, or deciding which colour a line, triangle or quad should use.
- [meta-commands](meta-commands/SKILL.md): Line type 0 comments and META commands: the 0 // comment form, generic 0 !COMMAND syntax, original commands STEP, WRITE/PRINT, CLEAR, PAUSE, SAVE, the file type line (!LDRAW_ORG, Official LCAD, Unofficial) and its type values, pointers to the header, CATEGORY/KEYWORDS, MPD and BFC extensions, and rules for naming new META commands. Use when parsing or writing comments, build steps, file headers or type lines, or when adding a custom META command.

## Source docs

Verbatim copies, for details not covered above:

- [documentation/ldraw-file-format/ldraw-file-format-specification/index.md](references/documentation-ldraw-file-format-ldraw-file-format-specification-index.md)
