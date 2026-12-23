---
name: snap-metas
description: 'Syntax of the LDCad part snapping metas used in shadow library part files: 0 !LDCAD SNAP_CLEAR, SNAP_INCL, SNAP_CYL, SNAP_CLP, SNAP_FGR, SNAP_GEN and SNAP_SPH with their properties (pos, ori, gender, secs, caps, grid, group, mirror, scale, slide, ...). Use when defining how parts connect and snap in LDCad, for example studs, pins, axles, clips, fingers or ball joints, or when reading or generating !LDCAD SNAP_ lines.'
---

# Snap Metas

Write the `0 !LDCAD SNAP_*` lines that tell LDCad where and how a part connects to other parts. Meta syntax and value types are in the [parent skill](../SKILL.md). The files that hold these lines are shadow library files: see [shadow-library](../shadow-library/SKILL.md).

## How snapping works

Snap metas are currently used only in shadow library files, to add information to LDraw part files. They describe **hotspots and their shapes**. When you add a part to a model, LDCad tests all snap info on the source part against all snap info on the destination parts and picks the best or closest match, for example an axle pin into a beam hole.

| Meta | Keyword | Describes | Matched against |
| --- | --- | --- | --- |
| Clear | `SNAP_CLEAR` | Drops inherited snap info | n/a |
| Include | `SNAP_INCL` | Copies snap info from another shadow file | n/a |
| Cylinder | `SNAP_CYL` | Holes and pens: studs, axles, pins, beam holes | Cylinders, and clips |
| Clip | `SNAP_CLP` | Clip shapes. Always female | Male cylinders |
| Fingers | `SNAP_FGR` | Interlocking fingers (e.g. hinges) | Only other fingers |
| Generic | `SNAP_GEN` | Odd shapes with few counterparts: plugs, window glass | Only generic metas of the same `group` |
| Sphere | `SNAP_SPH` | Ball joints | Not stated in the docs |

`SNAP_SPH` is to be replaced by `SNAP_GEN` in LDCad 1.5, which adds parameters to the generic meta.

## Properties shared by most snap metas

| Property | Type | Default | Meaning |
| --- | --- | --- | --- |
| `id` | string | empty | Optional name. A later `SNAP_CLEAR [id=...]` can drop this info in higher level parts. |
| `group` | string | empty | Only snap info with the same group string can match. Use it to stop unwanted matches on complicated shapes. |
| `pos` | vector | empty | Position of the shape. |
| `ori` | 3x3 matrix | empty | Orientation of the shape. |
| `scale` | enum | `none` | How scaled references to the master part pass the info on. `none`, `YOnly`, `ROnly`, `YandR`. |
| `mirror` | enum | see below | How mirrored references pass the info on. `none`, or `cor` (flip a radius axis to correct). |
| `gender` | enum | `male` | `M` pen or `F` hole. |

All snap info is Y-axis oriented.

## SNAP_CLEAR

Flushes snap info collected so far for the current part. Use it to replace inherited info, e.g. from an axle primitive that is only part of a bigger shape.

```
0 !LDCAD SNAP_CLEAR [id=axleHole]
```

`id`: clear only info that came from snap info with this ID. Leave it empty to clear everything for the part.

## SNAP_INCL

Adds the info of another shadow file to this part, **not recursively**.

```
0 !LDCAD SNAP_INCL [ref=connhole.dat] [pos=-50 10 0] [ori=0 -1 0 0 0 -1 1 0 0] [grid=C 1 C 3 20 20]
```

| Property | Type | Meaning |
| --- | --- | --- |
| `ref` | ldrawRef | Source shadow file. Local part references only. |
| `pos`, `ori`, `scale` | vector, 3x3 matrix, vector | Placement of the included info. `scale` is optional. |
| `grid` | mixed array | Repeat the include on a grid. |
| `ID` | string | Same use as `id`. |

## SNAP_CYL

The main snap meta. It describes holes and pens by their diameters and length pattern.

```
0 !LDCAD SNAP_CYL [id=connhole] [gender=F] [caps=none] [secs=R 8 2  R 6 16  R 8 2] [center=true] [slide=true] [pos=0 0 0] [ori=1 0 0 0 1 0 0 0 1]
```

| Property | Type | Default | Meaning |
| --- | --- | --- | --- |
| `gender` | enum | `male` | `M` pen, `F` hole. |
| `secs` | mixed array | empty | Shape along the negative Y axis, as blocks of `shapeVariant radius length`. |
| `caps` | enum | `one` | Which ends are closed. |
| `grid` | mixed array | empty | Repeat the shape on a grid. |
| `center` | boolean | `false` | Center the shape at its position. |
| `slide` | boolean | `false` | Matching parts may slide instead of just snapping. |
| `scale` | enum | `none` | See the shared table. |
| `mirror` | enum | `cor` | See the shared table. |

`secs` shape variants:

| Variant | Shape |
| --- | --- |
| `R` | Round |
| `A` | Axle |
| `S` | Square |
| `_L` | Flexible radius extension of the **previous** block, e.g. the tip of a technic pin that compresses in a hole |
| `L_` | Same, but extending the **next** block |

A plain stud is one block: `R 8 4`. A technic beam hole is three: `R 8 2 R 6 16 R 8 2`.

`caps` values:

| Value | Meaning |
| --- | --- |
| `none` | Open ended, e.g. male axle, female beam hole. |
| `one` | One closed end: A (bottom) for male shapes, B (top) for female shapes. |
| `two` | Closed at both sides, e.g. the male bar of a minifig suitcase handle. |
| `A` | Bottom closed, e.g. a stud. |
| `B` | Top closed, e.g. an anti stud. |

`scale` values: `none` (never inherit scaled info), `YOnly` (inherit if only Y is scaled), `ROnly` (inherit if only the radius is scaled, symmetrically), `YandR` (either of the two).

`slide`: if either part of a matched pair has `slide=true`, the user can slide them together. Limit it to shapes that really slide (clips, bushes, gears). On studs it causes unwanted sliding in anti studs.

### Grid syntax

`grid=Xcnt Zcnt Xstep Zstep`, in the orientation of `ori`. Put `C` before a count to center the grid on that axis. Without `C` the axis adds to `pos`.

| Example | Result |
| --- | --- |
| `grid=4 8 20 20` | 4x8 grid of studs, starting at `pos` |
| `grid=C 4 C 8 20 20` | Same grid, centered on `pos` |

## SNAP_CLP

Clip shapes. Always female, tested against male cylinders.

```
0 !LDCAD SNAP_CLP [radius=4] [length=8] [pos=0 0 0] [ori=1 0 0 0 1 0 0 0 1] [center=true]
```

Own properties: `radius` (float, default 4.0, inner radius at rest), `length` (float, default 8.0, length or width of the clip's partial hole). Also takes `ID`, `pos`, `ori`, `center`, `slide`, `scale`, `mirror` as in SNAP_CYL.

## SNAP_FGR

Interlocking fingers, tested only among themselves.

```
0 !LDCAD SNAP_FGR [group=lckHng] [genderOfs=M] [seq=4.5 8 4.5] [radius=6] [center=true] [pos=-30 10 0] [ori=1 0 0 0 0 1 0 -1 0]
```

| Property | Type | Default | Meaning |
| --- | --- | --- | --- |
| `genderOfs` | enum | `male` | Gender of the first finger, `M` or `F`. |
| `seq` | float array | empty | Width of each finger. |
| `radius` | float | empty | Outer radius of the finger tip. Usually beveled, so it is the main snapping parameter. |

Also takes `ID`, `group`, `pos`, `ori`, `center`, `scale`, `mirror`.

## SNAP_GEN

Very oddly shaped things with few counterparts. Matching uses only generic metas with the same `group` name. The bounding info only helps choose the best candidate when pairs are close together.

```
0 !LDCAD SNAP_GEN [group=nxtc] [gender=M] [pos=0 -1.5 1.5] [ori=1 0 0 0 0 1 0 -1 0] [bounding=box 12.5 16.5 8]
```

`bounding` (mixed array) shapes:

| Shape | Format | Example |
| --- | --- | --- |
| `pnt` | no extra info | `pnt` |
| `box` | x, y, z radii | `box 10 8 10` |
| `cube` | half size | `cube 8` |
| `cyl` | radius, length | `cyl 8 20` |
| `sph` | radius | `sph 8` |

Also takes `ID`, `group`, `pos`, `ori`, `gender`, `scale`, `mirror`.

## SNAP_SPH

Spherical objects such as ball joints. Matched pairs snap using their current orientation in the editor, since ball joints move freely.

```
0 !LDCAD SNAP_SPH [gender=M] [radius=4]
```

Own property: `radius` (float). `scale` allows only `none` and `ROnly`. Also takes `ID`, `pos`, `ori`, `gender`, `mirror`.

## Pitfalls

- The docs write the identifier as `ID` in the tables and `id` in the examples. Use the lowercase form from the examples.
- The docs give `mirror` a default of `cor` for `SNAP_CYL` but `none` for the other metas, which say "see cylinder meta". Set `mirror` explicitly when it matters.
- Inherited snap info from primitives stays until you drop it with `SNAP_CLEAR`.
- `SNAP_INCL` is not recursive. Include each file you need.
- `SNAP_FGR` and `SNAP_GEN` only ever match their own kind, so a finger shape never snaps to a cylinder.

## Source docs

Verbatim copies, for details not covered above:

- [meta-snap.md](references/meta-snap.md)
