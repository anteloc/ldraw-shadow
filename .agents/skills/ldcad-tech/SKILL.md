---
name: ldcad-tech
description: 'Technical reference for LDCad (Roland Melkert''s LDraw editor): its text-based configuration and support files and its LDraw format extensions, the 0 !LDCAD meta lines. Covers the meta line syntax ([option=value] parameters and value types) and routes to the subskills. Use when a request mentions LDCad, !LDCAD metas, snap metas, the shadow library or offLibShadow.csl, part bin (.pbg) or color bin (.cbg) files, path or spring parts, main.cfg, LDCad.cfg, or GUI templates, or when reading, writing or customizing any LDCad file.'
---

# LDCad Technical Reference

LDCad is Roland Melkert's LDraw editor. Almost everything that configures it, or that it adds to LDraw files, is plain text. This skill gives the facts every LDCad file task needs: what the files are, the syntax shared by all `0 !LDCAD` meta lines, and which subskill covers each file or meta.

The docs assume the latest LDCad and the latest LDraw library.

## The files

All LDCad configuration and support files are text based and/or LDraw format extensions. Edit them with a plain text editor, and edit configuration files only while LDCad is closed.

| Files | What they do | Subskill |
| --- | --- | --- |
| LDraw files containing `0 !LDCAD SNAP_*` lines, shadow library folder or `.csl` zip (default `offLibShadow.csl`) | Add part snapping information to official parts | [shadow-library](shadow-library/SKILL.md), [snap-metas](snap-metas/SKILL.md) |
| LDraw files containing `0 !LDCAD CONTENT`, `PATH_*`, `SPRING_*` lines; template and donor files | Flexible parts (hoses, chains, springs) | [path-and-spring-content](path-and-spring-content/SKILL.md) |
| LDraw files containing `0 !LDCAD GROUP_*` and `MARKER` lines | Groups and alignment markers inside models | [groups-and-markers](groups-and-markers/SKILL.md) |
| `partBin.fav`, `partBin.his`, `partBinGroups.inf`, `*.inv`, `*.pbg` | Part bin content | [part-bin](part-bin/SKILL.md) |
| `colorBin.fav`, `colorBin.his`, `*.cbg` | Color bin content | [color-bin](color-bin/SKILL.md) |
| `main.cfg`, `seeds.cfg`, `LDCad.cfg`, GUI template folder with `main.gui` | Settings, folder locations, look and feel | [config-and-gui](config-and-gui/SKILL.md) |

The docs say to look in LDCad's FAQ for where the configuration folder is on your system. That page is not part of this skill.

## LDCad meta lines

LDCad extends the LDraw format with its own line type 0 meta lines. Three generic rules:

1. They all start with `0 !LDCAD`.
2. At least one subtype keyword follows `!LDCAD` directly.
3. The rest are optional parameters in the `[option=value]` format, separated by a space.

```
0 !LDCAD GROUP_NXT [ids=0] [nrs=2]
0 !LDCAD SNAP_CYL [id=connhole] [gender=F] [caps=none] [secs=R 8 2  R 6 16  R 8 2] [center=true]
```

Values can contain spaces (vectors, matrices, arrays), so split the parameters on the `[...]` brackets, not on whitespace. A `string` value may hold any non line breaking character except `[` and `]`.

```python
import re

def parse_ldcad_meta(line: str):
    # "0 !LDCAD KEYWORD [a=1] [b=x y z]" -> ("KEYWORD", {"a": "1", "b": "x y z"})
    head, _, rest = line.partition("[")
    keyword = head.split()[2]
    params = dict(re.findall(r"\[(\w+)=([^\]]*)\]", "[" + rest))
    return keyword, params
```

A default applies only when the parameter is absent from the line. Which metas must sit in the file header is stated per meta in the subskills.

### Value types

| Type | Default | Meaning |
| --- | --- | --- |
| float | 0.0 | Decimal number. Always `.` as decimal character, whatever the OS country setting. |
| integer | 0 | Whole number. |
| boolean | false | `true` or `false`. |
| string | empty | Free text, except `[` and `]`. |
| enum | empty | One of a short list of strings, depending on the meta. |
| ldrawRef | empty | Reference to another LDraw file, resolved with the normal LDraw search locations. LDCad accepts `\` and `/` and always writes `\`. |
| ldrawColNr | 16 | 32 bit unsigned integer, an LDraw colour number. |
| relFileName | empty | File name relative to the containing LDraw file. |
| unit | 0 | Float with an optional unit. No unit means LDraw coordinates. Supported: `mm`, and `%` (a percentage of another value, only where the property allows it). |
| *typeName* array | n type defaults | N values separated by a space. Order matters. |
| *typeName* list | n type defaults | N values separated by a comma. Each value is a standalone record. |
| LDraw matrix | `0 0 0 1 0 0 0 1 0 0 0 1` | Position vector plus 3x3 matrix, as in an LDraw type 1 line. |
| 3x3 matrix | `1 0 0 0 1 0 0 0 1` | Orientation matrix, in the order of the last nine numbers of an LDraw matrix. |
| vector | `0 0 0` | X, Y and Z floats. |

## Which subskill for which task

| Task | Open |
| --- | --- |
| Add or fix snap (connection) info of an official part | [shadow-library](shadow-library/SKILL.md), then [snap-metas](snap-metas/SKILL.md) |
| Build or edit a hose, chain, spring, template or donor | [path-and-spring-content](path-and-spring-content/SKILL.md) |
| Read or write LDCad groups or markers in a model | [groups-and-markers](groups-and-markers/SKILL.md) |
| Rearrange or filter the part bin | [part-bin](part-bin/SKILL.md) |
| Change the colors shown in the color bin | [color-bin](color-bin/SKILL.md) |
| Move LDCad folders, make a portable install, restyle the GUI | [config-and-gui](config-and-gui/SKILL.md) |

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

- [shadow-library](shadow-library/SKILL.md): How an LDCad shadow library works: a folder or .csl zip laid out like an official LDraw library whose same-named .dat files add information (such as !LDCAD snap metas) to official parts when loaded, the default offLibShadow.csl, assigning it in Prefs/LDraw search locations, unpacking, editing, repacking and sharing it. Use when adding or correcting snap info for official parts, building or editing a shadow library, or working with offLibShadow.csl or a .csl file.
- [snap-metas](snap-metas/SKILL.md): Syntax of the LDCad part snapping metas used in shadow library part files: 0 !LDCAD SNAP_CLEAR, SNAP_INCL, SNAP_CYL, SNAP_CLP, SNAP_FGR, SNAP_GEN and SNAP_SPH with their properties (pos, ori, gender, secs, caps, grid, group, mirror, scale, slide, ...). Use when defining how parts connect and snap in LDCad, for example studs, pins, axles, clips, fingers or ball joints, or when reading or generating !LDCAD SNAP_ lines.
- [path-and-spring-content](path-and-spring-content/SKILL.md): LDCad generated content for flexible parts: the content, generated and script metas, path content (PATH_POINT, PATH_CAP, PATH_ANCHOR, PATH_SKIN, PATH_LENGTH metas) and spring content (SPRING_POINT, SPRING_CAP, SPRING_ANCHOR, SPRING_SECTION metas), plus template files and donor files. Use when creating or editing hoses, chains, springs or shock absorbers, writing path or spring templates and donors, or parsing the generated fallback content in LDCad files.
- [groups-and-markers](groups-and-markers/SKILL.md): LDCad grouping metas that nest groups of parts across LDraw files (GROUP_DEF, GROUP_NXT, GROUP_OBJ) and the MARKER tool meta used to align and rotate things. Use when reading or writing LDCad groups in models, keeping group IDs (LID, GID) consistent, or adding markers.
- [part-bin](part-bin/SKILL.md): Customizing LDCad's part bin: partBin.fav, partBin.his, partBinGroups.inf, .inv and .pbg part bin group files, group kinds (basic, filter, folder list, category list, favorites, history, overview), group and part reference lines, and filter rule types, conditions and examples. Use when adding, reordering or filtering part bin groups, writing a .pbg file, or showing templates, categories or favorites in the part bin.
- [color-bin](color-bin/SKILL.md): Customizing LDCad's color bin: colorBin.fav, colorBin.his and .cbg color bin group files, group kinds (menu, static, history, favorite, filter, system root) and filter rules. Use when changing which colors appear in the color bin, writing a .cbg file, or grouping colors.
- [config-and-gui](config-and-gui/SKILL.md): LDCad configuration and look: main.cfg, seeds.cfg, LDCad.cfg ([paths], [options], [defaults], path variables such as appDir) and GUI templates (main.gui options and fonts sections, template images, the [guiTemplate] setting in main.cfg). Use when relocating LDCad folders, setting up portable or multi-instance installs, or customizing LDCad's colors, fonts and icons.

## Source docs

Verbatim copies, for details not covered above:

- [index.md](references/index.md)
- [meta-syntax.md](references/meta-syntax.md)
