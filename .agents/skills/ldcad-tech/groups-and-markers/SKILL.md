---
name: groups-and-markers
description: LDCad grouping metas that nest groups of parts across LDraw files (GROUP_DEF, GROUP_NXT, GROUP_OBJ) and the MARKER tool meta used to align and rotate things. Use when reading or writing LDCad groups in models, keeping group IDs (LID, GID) consistent, or adding markers.
---

# Groups and Markers

Read and write the LDCad metas that record groups of parts inside LDraw files (`GROUP_DEF`, `GROUP_NXT`, `GROUP_OBJ`) and the `MARKER` alignment tool. Meta syntax and value types are in the [parent skill](../SKILL.md).

## How groups are stored

LDCad supports nested, recursive groups. A group can hold parts and other groups, even when they are spread over several (recursively used) LDraw files. LDCad keeps this together with three meta lines:

| Meta | Where | Purpose |
| --- | --- | --- |
| `GROUP_DEF` | Header only | Declares a group inside this LDraw file. |
| `GROUP_NXT` | Just before a member line | Adds the **next** LDraw line to one or more groups. |
| `GROUP_OBJ` | Header only | Adds non-saved LDCad content (auto groups such as path start and end points) to groups. |

Each LDraw file that contains group members needs a `GROUP_DEF` for each group. `GROUP_NXT` refers to a definition by its local `LID`, so lines stay short.

```
0 !LDCAD GROUP_DEF [topLevel=true] [LID=0] [GID=EjSe9B4luQa] [name=Group 1] [center=0 12 0]
0 !LDCAD GROUP_NXT [ids=0] [nrs=2]
0 !LDCAD GROUP_OBJ [ids=0] [nrs=2] [refName=Path start]
```

## GROUP_DEF

| Property | Type | Default | Meaning |
| --- | --- | --- | --- |
| `topLevel` | boolean | `true` | Is this the group's top level LDraw file. |
| `LID` | integer | 0 | Number identifying this definition within this LDraw file. |
| `GID` | string | empty | Pseudo globally unique ID of the group. It must be globally unique, because groups can span several files. |
| `name` | string | `Group n` | Group name, unique among all top level groups in this file. Default is generated (`Group 1`, `Group 2`, ...). Used only if `topLevel` is `true`. |
| `center` | vector | empty | Relative center of the group. Used only if `topLevel` is `true`. |

## GROUP_NXT

Marks the LDraw line that **follows** it as a group member. If that line is of a kind LDCad cannot group, the meta is ignored.

| Property | Type | Meaning |
| --- | --- | --- |
| `ids` | integer list | The `LID` of each local group definition this item belongs to. |
| `nrs` | integer list | Index of this item in each referenced group's member list, one per value in `ids`. |

`nrs` is only used to sort members while loading, so the numbers may change at the next save. `nrs` should have as many elements as `ids`.

## GROUP_OBJ

Almost identical to `GROUP_NXT`, but for objects that LDCad does not save as lines, and only in the header.

| Property | Type | Meaning |
| --- | --- | --- |
| `ids`, `nrs` | integer list | As in `GROUP_NXT`. |
| `refName` | enum | Name of the referenced object. |

## MARKER

Markers help align oddly shaped things and rotate selections.

```
0 !LDCAD MARKER [posOri=-50 -24 0 1 0 0 0 1 0 0 0 1] [lengths=30 30 30 30 30 30]
```

| Property | Type | Default | Meaning |
| --- | --- | --- | --- |
| `posOri` | LDraw matrix | empty | Placement matrix. |
| `lengths` | integer array | `30 30 30 30 30 30` | Lengths of the negative x, positive x, negative y, positive y, negative z and positive z axes. |
| `isTemp` | bool | `false` | If `true`, LDCad removes the marker at the next save. |
| `name` | string | empty | Optional name. |

## Pitfalls

- Keep `GID` globally unique. The docs require it because one group can be spread over several files.
- `GROUP_DEF` and `GROUP_OBJ` belong in the file header. `GROUP_NXT` goes directly above the line it groups.
- Do not rely on `nrs` values surviving a save. They only order members on load.
- Keep `ids` and `nrs` the same length.

## Source docs

Verbatim copies, for details not covered above:

- [meta-groups.md](references/meta-groups.md)
