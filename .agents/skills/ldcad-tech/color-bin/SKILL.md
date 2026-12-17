---
name: color-bin
description: 'Customizing LDCad''s color bin: colorBin.fav, colorBin.his and .cbg color bin group files, group kinds (menu, static, history, favorite, filter, system root) and filter rules. Use when changing which colors appear in the color bin, writing a .cbg file, or grouping colors.'
---

# Color Bin Files

Configure which colours LDCad's color bin shows, by editing its text files: favorites, history and the `*.cbg` color bin group files. Shared syntax is in the [parent skill](../SKILL.md). The part bin uses the same file structure: see [part-bin](../part-bin/SKILL.md).

## The three file kinds

| File | Purpose | Edit by hand? |
| --- | --- | --- |
| `colorBin.fav` | Your favorite colours, in the config folder. Shown by a `favorite` group. | No. Delete it (LDCad closed) to clear it. It is recreated at next start. |
| `colorBin.his` | Your complete colour usage history, in the config folder. Shown by a `history` group. | No. Same as above. |
| `*.cbg` | Color bin group files: one per menu or colour wheel in the color bin tree. | Yes. |

## Folder layout

All `*.cbg` files live in the `colorBin` folder of the installation. It holds `sysRoot.cbg` and a `default` subfolder with the official color bin. **Do not edit `default`.**

To make your own color bin:

1. Copy the `default` folder next to it and rename it.
2. The new folder is picked up automatically if it contains at least a `root.cbg`.
3. With more than one folder in `colorBin`, the color bin root lists the folders. With a single folder, its root group is the root.

## File structure

```
[optionsSection]
option1=value
option2=value

<itemsSection>
itemValue1
itemValue2
```

## Options shared by most group kinds

| Option | Meaning |
| --- | --- |
| `kind` | `menu`, `static`, `history`, `favorite`, `filter` or `sysRoot`. |
| `caption` | Text at the top of the color bin, and in menus that refer to this group. Keep it to a couple of words. |
| `description` | Hint text in LDCad's hint bar. |
| `sortOn` | `none`, `number` (LDraw colour number) or `timestamp` (if any). Not used by `menu` and `sysRoot`. |
| `sortDesc` | `true` or `false`: sort descending. Not used by `menu` and `sysRoot`. |

## Group kinds

### menu

Chooses among subgroups. Items are cbg file names **without extension**, relative to the location of `root.cbg`. Any kind of cbg can be listed.

```
[options]
kind=menu
caption=group caption
description=some short description

<items>
someGroupFileWithoutTheCbgExtension1
someGroupFileWithoutTheCbgExtension2
```

### static

A colour wheel of hand picked LDraw colours. One LDraw colour number per line.

```
[options]
kind=static
caption=group caption
description=some short description
sortOn=number
sortDesc=false

<items>
LDrawColorNumber1
LDrawColorNumber2
```

### history

Shows part of `colorBin.his` in a colour wheel. Adds `timeFrame=7`: how many days back to look. `0` shows all history items.

```
[options]
kind=history
caption=group caption
description=some short description
sortOn=number
sortDesc=false
timeFrame=7
```

### favorite

Shows `colorBin.fav` in a colour wheel. Options: `kind=favorite`, `caption`, `description`, `sortOn`, `sortDesc`.

### filter

Probably the most important kind. It shows part of the current LDCad LDraw palette, chosen by rules.

```
[options]
kind=filter
caption=group caption
description=some short description
sortOn=number
sortDesc=false

<filter>
filterRule1
filterRule2
```

Each rule line is `include` or `exclude` followed by one characteristic. Prefix the characteristic with `!` to match colours that do **not** have it.

| Characteristic | Matches |
| --- | --- |
| `all` | All colours in the palette. |
| `transparent` | Transparent colours. |
| `plastic` | Plastic colours. |
| `chrome` | Chrome colours. |
| `pearl` | Pearl colours. |
| `rubber` | Rubber colours. |
| `metal` | Metal colours. |
| `matteMetal` | Matte metal colours. |
| `system` | Special reserved LDraw colour numbers (e.g. 16). |
| `decoded` | RGB decoded colours. |
| `calcedDither` | Colours made by dithering two others in the palette. |
| `calcedTransparent` | Colours made by changing the opacity of another palette colour. |

Examples:

```
<filter>
include all
exclude calcedDither
exclude decoded
exclude system
```
All "normal" colours: take everything, then remove the special ones.

```
<filter>
include !metal
```
Every palette colour except metal ones.

```
<filter>
include decoded
exclude transparent
```
All RGB decoded colours except transparent ones.

### sysRoot

Top level `sysRoot.cbg`, part of the default install and overwritten on upgrades. Do not edit it, or keep notes of your changes to reapply after upgrades.

```
[options]
kind=sysRoot
caption=group caption
description=some short description
sorted=true
sortInsens=true

<ignore>
someFolderName1
someFolderName2
```

| Option | Meaning |
| --- | --- |
| `sorted` | `true` to sort the folder list. |
| `sortInsens` | If sorted, `true` for case insensitive sorting. |
| `<ignore>` | Folder names to hide from the color bin menu, even if they hold a `root.cbg`. Use it to mask old versions or prototypes. |

## Pitfalls

- Never edit the `default` folder. Copy it.
- The color bin uses `kind=favorite`, the part bin `kind=favorites`.
- Menu items have no `.cbg` extension.
- Filter rules start with `include` or `exclude` only. The `keep` and `static` rules of the part bin are not documented for the color bin.
- Edit configuration files with LDCad closed.

## Source docs

Verbatim copies, for details not covered above:

- [colBin.md](references/colBin.md)
