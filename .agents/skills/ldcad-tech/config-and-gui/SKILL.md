---
name: config-and-gui
description: 'LDCad configuration and look: main.cfg, seeds.cfg, LDCad.cfg ([paths], [options], [defaults], path variables such as appDir) and GUI templates (main.gui options and fonts sections, template images, the [guiTemplate] setting in main.cfg). Use when relocating LDCad folders, setting up portable or multi-instance installs, or customizing LDCad''s colors, fonts and icons.'
---

# Config Files and GUI Templates

Configure where LDCad keeps its files and how it looks: `main.cfg`, `seeds.cfg`, `LDCad.cfg` and GUI templates. Shared syntax is in the [parent skill](../SKILL.md). The shadow library settings tie in with [shadow-library](../shadow-library/SKILL.md).

All of these are plain text, ini-like files you can edit by hand **while LDCad is closed**. The docs point to LDCad's FAQ for where the configuration folder is. That page is not part of this skill.

## Config files

| File | Where | Purpose |
| --- | --- | --- |
| `main.cfg` | Central (per user) config folder | All settings from the prefs menu, program state (window sizes, locations), and some expert options with no GUI. Not documented option by option. |
| `seeds.cfg` | Central (per user) config folder | Tracks sync between seed files and their targets (e.g. the `partBin` folder produced by `seeds/partBin.sf`). Leave it alone: wrong edits can break LDCad's upgrade process. |
| `LDCad.cfg` | Next to the LDCad executable, optional | Sets LDCad's internal environment: where data files go and core defaults. Read only if present. |

## LDCad.cfg

Default contents, used when no file exists (version 1.5 Alpha 3 and later):

```
[paths]
logDir=<appDir>/logs
cfgDir=<appDir>/config
guiDir=<appDir>/gui
resourcesDir=<appDir>/resources
colorBinDir=<appDir>/colorBin
partBinDir=<appDir>/partBin
examplesDir=<appDir>/examples
templatesDir=<appDir>/templates
donorsDir=<appDir>/donors
shadowDir=<appDir>/shadow
dirSeeds=<appDir>/seeds

[options]
readOnly=false
useSeeds=true
useSingleInstance=true

[defaults]
ipcIDStr=LDCadIPC
defLibCSL=offLib/offLibShadow.csl
defConfigLDR=LDConfig.ldr
```

### [paths]

Tells LDCad where its system files are. Values may use variables in `<` and `>`:

| Variable | Value |
| --- | --- |
| `appDir` | Absolute path of the executable, without the last separator. |
| `appSubDir` | Parent folder of the executable. |
| `userAppDataDir` | The user's application data folder (the `appdata` environment variable on Windows, `HOME` on Linux). |
| `userDocDir` | The user's documents folder (My Documents on Windows, `HOME` on Linux). |

### [options]

Core features that must be set before `main.cfg` is read.

| Option | Meaning |
| --- | --- |
| `readOnly` | `true`: LDCad never writes to disk (e.g. for a CD-ROM). The docs say this is **not yet fully implemented**. The default contents spell it `readOnly`, the prose `readonly`. |
| `useSeeds` | Whether seed files are used, synced and deployed. |
| `useSingleInstance` | Whether single instance protection is used. |

### [defaults]

| Option | Meaning |
| --- | --- |
| `ipcIDStr` | Inter process communication socket name. Change it so several LDCad versions have separate single instance protection. |
| `defLibCSL` | Shadow file, relative to the central shadow folder, used when the official library is first located or given. |
| `defConfigLDR` | LDraw colour definition file used when LDCad first starts and initialises the official library info. |

## GUI templates

Nearly all colours, pictures and fonts of LDCad's OpenGL GUI can be changed through a GUI template. Always edit a **copy** of the default template: program upgrades overwrite your changes.

Templates live in the `gui` configuration folder, which holds a `readme.txt` and a `default` folder.

### Create and select a template

1. Close LDCad.
2. Copy the `default` folder and rename it, e.g. `myGUI`.
3. In `main.cfg`, find the `[guiTemplate]` line and change `name=default` below it to `name=myGUI`.
4. Save the file. LDCad now uses your template. It looks identical until you change something.

### Images

The template folder holds mostly PNG textures for buttons, icons and so on. You can replace them with your own.

- Keep the original dimensions where you can: some are semi hard coded to force layouts.
- Keep transparency where the original has it.
- Some images are made transparent automatically, using the **upper left pixel** as background colour. Make sure that pixel is a sensible choice.

### main.gui

Required in every template folder, next to the pictures. It defines all colours and fonts and is the easiest part to adjust. It is an ini file with two sections: `options` and `fonts`.

#### Options section

Colour definitions only:

```
colorName=R G B
```

`R`, `G` and `B` are numbers from 0.0 to 1.0. Most colour names tell you where they are used. Keep enough contrast between background and foreground colours.

#### Fonts section

```
itemName=fontName1, fontName2, fontName3, ...., fontSize
```

- `fontName` is a literal font (file) name that must be findable in the OS font library. LDCad looks for a `.ttf` or `.ttc` file in the font search locations, and **first inside the template folder**. As a last resort, put the font file there.
- If the first name cannot be resolved, the next is tried, and so on. For a universal template, give separate font names for Windows and Linux, as few fonts exist on both.
- `fontSize` is the size in pixels. Pick a size the font supports and that stays readable.
- Keep mono-spaced fonts mono-spaced: LDCad may assume it in places.
- LDCad renders any 16 bit Unicode character, but only if the font has it.
- Extra font search locations go in the `userFontLocations` section of `main.cfg`, which makes the template non portable. Exact default locations per OS are given in LDCad's log files.
- Font usage does not yet scale perfectly with very different font sizes. The docs say this will improve.

## Pitfalls

- Edit config files only while LDCad is closed.
- Never edit the `default` GUI template: upgrades overwrite it.
- Leave `seeds.cfg` alone.
- `readOnly=true` is not fully implemented. Do not rely on it to protect files.

## Source docs

Verbatim copies, for details not covered above:

- [config.md](references/config.md)
- [gui.md](references/gui.md)
