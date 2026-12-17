---
name: shadow-library
description: 'How an LDCad shadow library works: a folder or .csl zip laid out like an official LDraw library whose same-named .dat files add information (such as !LDCAD snap metas) to official parts when loaded, the default offLibShadow.csl, assigning it in Prefs/LDraw search locations, unpacking, editing, repacking and sharing it. Use when adding or correcting snap info for official parts, building or editing a shadow library, or working with offLibShadow.csl or a .csl file.'
---

# Shadow Library

Understand, edit and share an LDCad shadow library: the place where LDCad gets extra information, such as snap metas, for official LDraw parts. The meta line syntax is in the [parent skill](../SKILL.md). The snap lines themselves are in [snap-metas](../snap-metas/SKILL.md).

## What it is

A shadow library is a collection of LDraw part files **organized identically to an official LDraw library release**. It is either:

- a plain folder, or
- a zip file renamed to **`.csl`**.

You assign it to a library location in the LDCad **Prefs/LDraw** search locations dialog. After that, whenever LDCad loads an item from that library it also loads the same-named file from the shadow library, if there is one, and adds its useful information to the in-memory official part.

Example: when `3001.dat` is loaded from the official `parts` folder, LDCad checks for `3001.dat` in the shadow location's `parts` folder. If it exists, LDCad loads it and adds its information (such as `!LDCAD` snap metas) to the official `3001.dat` data. The official file on disk is not changed.

Today shadow libraries are used only to add part snapping information to a growing subset of official parts. The default one is `offLibShadow.csl`.

## Edit the default shadow library

1. Unpack `offLibShadow.csl` with any tool that handles zip. Copy or rename it to `.zip` first if the tool needs that.
2. Edit the shadow `.dat` files in any plain text editor. To get started, browse some of the larger existing `.dat` files and read the included `ruleInfo.txt`.
3. Write snap information with the metas in [snap-metas](../snap-metas/SKILL.md).
4. Point LDCad at the unpacked folder: update the LDraw search location of the library that uses the shadow library. The dialog accepts either a compressed file or a normal folder.
5. When done, repack the folder into a `.csl` zip. Loading the compressed version is faster when LDCad loads models.

## Share changes

If you add or correct shadow information for official parts, send it to the LDCad author. They may include it in future releases of the default shadow library.

## Related settings

The central shadow folder and the default shadow file are set in `LDCad.cfg` (`shadowDir`, `defLibCSL`). See [config-and-gui](../config-and-gui/SKILL.md).

## Pitfalls

- Keep the folder layout identical to the official library, or the shadow file will not be found for its part.
- Update the search location after unpacking. LDCad only uses your modified copy once the LDraw search location points to it.
- Do not expect a shadow file to replace the official part. LDCad only adds information to it.

## Source docs

Verbatim copies, for details not covered above:

- [shadowLib.md](references/shadowLib.md)
