---
name: meta-commands
description: 'Line type 0 comments and META commands: the 0 // comment form, generic 0 !COMMAND syntax, original commands STEP, WRITE/PRINT, CLEAR, PAUSE, SAVE, the file type line (!LDRAW_ORG, Official LCAD, Unofficial) and its type values, pointers to the header, CATEGORY/KEYWORDS, MPD and BFC extensions, and rules for naming new META commands. Use when parsing or writing comments, build steps, file headers or type lines, or when adding a custom META command.'
---

# Comments and META Commands

Read and write line type 0: comments, META commands, the original drawing commands (`STEP`, `WRITE`, `PRINT`, `CLEAR`, `PAUSE`, `SAVE`) and the file type line. Parsing basics are in the [parent skill](../SKILL.md). Geometry lines are in [line-types](../line-types/SKILL.md) and colours in [colours](../colours/SKILL.md).

## Line type 0 forms

| Form | Status | Meaning |
| --- | --- | --- |
| `0 // <comment>` | Preferred | Comment. `<comment>` is any string. The `//` lets a parser stop processing the line. |
| `0 <comment>` | Deprecated | Comment without the marker. |
| `0 !<COMMAND> <parameters>` | Standard | META command. |

- If the first line of a file is a type 0 line, the rest of it is the file title (see the [Library Header specification](https://library.ldraw.org/documentation/ldraw-file-format/article/398)). This overrides any META command on that line.
- Write the keyword in **all caps**.
- `!` marks a META command. A few official commands predate it and have no `!`. All **new** official commands must start with `!`, and new unofficial commands should too.
- `<parameters>` is any string. If the command takes none, give none.

```python
def parse_type0(line: str):
    rest = line.split(None, 1)[1] if len(line.split(None, 1)) > 1 else ""
    if rest.startswith("//"):
        return "comment", rest[2:].strip()
    if rest.startswith("!"):
        keyword, _, params = rest[1:].partition(" ")
        return "meta", keyword, params.strip()
    return "legacy", rest                # may be a comment or an old command
```

## Original commands

These are defined in the file format spec itself. They describe the **original LDraw program**. Other programs may interpret them differently.

| Command | Format | Effect |
| --- | --- | --- |
| `STEP` | `0 STEP` | Ends a building step. The original program pauses until Enter is pressed and saves a bitmap of the current model to `ldraw\bitmap`. It equals `0 SAVE` then `0 PAUSE`. |
| `WRITE` | `0 WRITE <message>` | Shows `<message>` (any length) on screen. Not saved on bitmaps. |
| `PRINT` | `0 PRINT <message>` | Same as `WRITE`. |
| `CLEAR` | `0 CLEAR` | Erases everything drawn so far. Later lines draw as normal. |
| `PAUSE` | `0 PAUSE` | Stops parsing further lines until Enter is pressed. Saves no bitmap. |
| `SAVE` | `0 SAVE` | Saves a bitmap of the current drawing to `ldraw\bitmap`. Does not pause. |

For model software, `0 STEP` is the usual way to mark build steps.

## File type line

Tells what kind of file this is, and whether it belongs to the LDraw.org parts library.

```
0 !LDRAW_ORG <type> (qualifier(s)) (update-tag)
0 LDRAW_ORG <type> update-tag
0 Official LCAD <type> update-tag
0 Unofficial <type>
0 Un-official <type>
```

- `!LDRAW_ORG` is the current standard for official library files. Older files carry the `LDRAW_ORG` and `Official LCAD` forms.
- Parsers should treat the line as **case-insensitive and free-format**. Its exact format changed over time.
- Some older official files have no type code. Unofficial files may have varied values after the tag.

Valid `<type>` values:

| Type | Notes |
| --- | --- |
| Values in the [Official Library Header Specification](https://library.ldraw.org/documentation/ldraw-file-format/article/398) or the [OMR Specification](https://library.ldraw.org/documentation/official-model-repository-omr-standards/official-model-repository-omr-specification) | Official files |
| `File` | Only in unofficial files |
| `Submodel` | Only in unofficial files |
| `Element` | Obsolete, still on some files |
| `Sub-part` | Obsolete, still on some files |
| `Hi-Res Primitive` | Obsolete, still on some files |
| `Alias` | Obsolete, still on some files |
| `Cross-reference` | Obsolete, still on some files |

## Extensions defined elsewhere

These META command families are **not** defined here. The spec only points to them. Fetch the linked page before implementing one.

| Family | Document |
| --- | --- |
| Header statements | [Official Library Header Specification](https://library.ldraw.org/documentation/ldraw-file-format/article/398) |
| `CATEGORY`, `KEYWORDS` | [CATEGORY and KEYWORDS Language Extension](https://library.ldraw.org/documentation/ldraw-file-format/category-and-keywords-language-extension) |
| MPD statements | [MPD Language Extension](https://library.ldraw.org/documentation/ldraw-file-format/multi-part-document-mpd-and-image-embedding-data-language-extension) |
| BFC statements | [Back Face Culling (BFC) Language Extension](https://library.ldraw.org/documentation/ldraw-file-format/article/415) |
| Colour definitions | [Colour Definition Language Extension](https://library.ldraw.org/documentation/ldraw-file-format/article/299) |
| Unofficial commands | [List of known unofficial META commands](http://wiki.ldraw.org/index.php?title=List_of_Known_Unofficial_META_Commands) |

## Adding a new META command

1. Base the command on your program's name. A program called LDParser adding a command `EXAMPLE` writes `0 !LDPARSER EXAMPLE`.
2. Do not define commands whose name is similar to an existing one but whose function differs. It confuses users and gives wrong output.

## Pitfalls

- Do not treat every type 0 line as a comment. Check for `!` and for the original keywords.
- Do not rely on the original commands behaving the same in other programs.
- Do not forget the first-line rule: it is the file title, not a META command.
- Do not parse the `<message>` or `<comment>` as tokens. Keep it as one string.

## Source docs

Verbatim copies, for details not covered above:

- [documentation/ldraw-file-format/ldraw-file-format-specification/index.md](references/documentation-ldraw-file-format-ldraw-file-format-specification-index.md)
