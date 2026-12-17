---
name: path-and-spring-content
description: 'LDCad generated content for flexible parts: the content, generated and script metas, path content (PATH_POINT, PATH_CAP, PATH_ANCHOR, PATH_SKIN, PATH_LENGTH metas) and spring content (SPRING_POINT, SPRING_CAP, SPRING_ANCHOR, SPRING_SECTION metas), plus template files and donor files. Use when creating or editing hoses, chains, springs or shock absorbers, writing path or spring templates and donors, or parsing the generated fallback content in LDCad files.'
---

# Path and Spring Content

Define flexible parts (hoses, chains, rubber bands, springs, shock absorbers) as LDCad **generated content**, and manage the template and donor files that go with them. Meta syntax and value types are in the [parent skill](../SKILL.md). Part bin groups for templates are in [part-bin](../part-bin/SKILL.md).

## The model

A flexible part lives in its own LDraw (sub)file. Its header holds metas that describe it. LDCad generates the geometry from them. To make the model show correctly in other LDraw software too, LDCad can add plain LDraw **fallback code** to the same subfile, marked by a `GENERATED` meta.

| Kind | Header metas |
| --- | --- |
| Any generated content | `CONTENT` (required), `GENERATED`, `SCRIPT` |
| Path (bendable part) | `PATH_POINT`, `PATH_CAP`, `PATH_ANCHOR`, `PATH_SKIN`, `PATH_LENGTH` |
| Spring | `SPRING_POINT`, `SPRING_CAP`, `SPRING_ANCHOR`, `SPRING_SECTION` |

The docs require the point, path cap, anchor, skin, length and section metas to be in the header, optionally kept grouped together. Put all of them there.

## Content management metas

### CONTENT

Tells LDCad to treat the subfile's content in a special, non-model way. Must be in the header. `type` decides which other properties apply.

```
0 !LDCAD CONTENT [type=path] [addFallBack=default] [looped=false] [displayKind=mm] [curveStep=0] [displayLenCor=0]
```

| Property | Type | Default | Meaning |
| --- | --- | --- | --- |
| `type` | enum | empty | `path` or `spring`. |
| `addFallBack` | enum | empty | `default` (depends on file location), `never`, `always` (update fallback code on every save, default for normal locations), `remove` (remove existing fallback code, default for template locations). |
| `looped` | boolean | `false` | Path only. Loop back on itself instead of having start and end. |
| `displayKind` | enum | `mm` | Path only. Display unit: `mm`, `segs` or `links` (same value as segments). |
| `curveStep` | float | 0.0 | Path only. Internal curve resolution. Set it to the segment part length for static segments such as a technic chain. `0.0` means the default. |
| `displayLenCor` | integer | 0 | Path only. Correction to the total path length, in the `displayKind` unit, e.g. to add cap part lengths. |
| `cRes` / `cResLD` | integer | 16 | Spring only. Coil cylindrical resolution for OpenGL rendering / for the generated LDraw mesh. |
| `cDia` | unit | 8.0 | Spring only. Inner diameter of the coil. |
| `cRoll` | float | 0.0 | Spring only. Roll of the coil around the Y axis, in degrees. |
| `wRes` / `wResLD` | integer | 8 | Spring only. Wire cylindrical resolution for OpenGL / for the LDraw mesh. |
| `wDia` | unit | 2.0 | Spring only. Wire diameter. |
| `wCol` | ldrawColNr | 16 | Spring only. Wire colour. |
| `sepMesh` | boolean | `false` | Spring only. Separate the wire from the main content even when it uses colour 16. If `false`, it is only separated for a non-16 colour. |

### GENERATED

Marks everything after it as maintained by an LDCad fallback generator. LDCad may replace or remove that whole section on save, so **do not hand-edit it**.

```
0 !LDCAD GENERATED [generator=LDCad 1.4b]
0 !LDCAD GENERATED [generator=LDCad 1.4b] [master=pump.ldr]
```

| Property | Type | Meaning |
| --- | --- | --- |
| `generator` | string | Version of the program that last created the content. For information only, not used when loading. |
| `master` | ldrawRef | Set when another generated block needs this one (e.g. the spring mesh of a shock absorber). The whole subfile is then managed by the master's generator and may be removed entirely, including lines above this meta up to and including `0 FILE`. The master must be in the same MPD. |

### SCRIPT

Links a Lua script to an LDraw (sub)file. Header only. Currently one per subfile.

```
0 !LDCAD SCRIPT [source=5580.lua]
```

`source` (relFileName): relative file name of the Lua script.

## Path content

Several `PATH_` metas define a bendable part. Point metas define the route, skin metas fill it.

### PATH_POINT

A point the path must pass through. Multiple points are followed in line order.

```
0 !LDCAD PATH_POINT [type=bezier] [posOri=-110 0 0 1 0 0 0 1 0 0 0 1] [prevCPDist=25] [nextCPDist=25] [cirR=25] [cirDir=xyCW] [prevYRoll=0] [nextYRoll=0]
```

| Property | Type | Default | Meaning |
| --- | --- | --- | --- |
| `type` | enum | `bezier` | `bezier`: path goes through the point's center, with a control point in front and behind along the point's Y axis. `circle`: path goes around the center on a 2D plane with a custom radius. |
| `posOri` | LDraw matrix | empty | Position and orientation. The local Y axis guides the path direction. |
| `prevCPDist`, `nextCPDist` | float | 25.0 | Distance of the previous / next control point along the local Y axis. |
| `cirR` | float | 25.0 | Circle only. Radius. |
| `cirDir` | enum | `xyCW` | Circle only. Plane and winding: `xyCW`, `xyCCW`, `zyCW`, `zyCCW`. |
| `prevYRoll`, `nextYRoll` | float | 0.0 | Circle only. Roll in degrees the donor must have before following / after leaving the arc (e.g. a square rubber band going from a bush onto a beveled wheel). |

### PATH_CAP

Adds a static part, usually at the path ends (e.g. studs at both ends of a wire).

```
0 !LDCAD PATH_CAP [group=start] [color=16] [posOri=-170 8 0 1 0 0 0 1 0 0 0 1] [part=165.dat] [extraLen=0mm]
```

| Property | Type | Default | Meaning |
| --- | --- | --- | --- |
| `group` | enum | empty | Automatic group: `start` (the starting point, usually a cap plus the first path point) or `end`. |
| `color` | ldrawColNr | 16 | Colour of the cap part. |
| `posOri` | LDraw matrix | empty | Position and orientation of the cap. |
| `part` | ldrawRef | empty | The cap part. |
| `extraLen` | unit | `0mm` | Length of the cap. Corrects the total path length when the cap part already contains part of the flexible structure. |

### PATH_ANCHOR

Optionally forces a custom center for the `start` or `end` group. One anchor per group type per file.

```
0 !LDCAD PATH_ANCHOR [group=start] [posOri=-110 24 0 1 0 0 0 1 0 0 0 1]
```

`group` (`start` or `end`, each used at most once) and `posOri` (LDraw matrix).

### PATH_SKIN

Defines how to fill the path with **donor** parts. Every path subfile needs at least one skin. With several skins, the path length is divided among them according to their `seg*` properties.

```
0 !LDCAD PATH_SKIN [donCol=16] [donOri=1 0 0 0 1 0 0 0 1] [donPart=3001.dat] [donYSize=100%] [donCen=absCen] [donCenYOfs=0] [donFinScale=fitDon2Seg] [donPlace=refsDyn] [donYAlign=0] [donInline=false] [segSize=100%] [segSizeTol=5%] [segsCnt=0] [segsGrp=0] [segsMaxMerge=1] [segsMrgAng=0] [segsEdgeDelKind=keepFirstLeft]
```

Donor properties (`don*`):

| Property | Type | Default | Meaning |
| --- | --- | --- | --- |
| `donCol` | ldrawColNr | 16 | Donor colour. |
| `donOri` | 3x3 matrix | empty | Corrects the donor's orientation so it is Y axis oriented. The donor is "smeared" along the path in its local Y direction. |
| `donPart` | ldrawRef | empty | LDraw file used to fill the path. Prefer simple parts. |
| `donYSize` | unit | `100%` | Base donor size in Y. A 2 ldu tube can be stretched to 10 ldu, or 4 times with `400%`. |
| `donCen` | enum | `absCen` | Working center: `partCen` (part origin), `absCen` (absolute center), `absYCen` (origin for X and Z, absolute center for Y), `absXZCen` (absolute center for X and Z, origin for Y). |
| `donCenYOfs` | float | 0.0 | Extra Y offset, applied after `donOri`, `donYSize` and `donCen`. |
| `donFinScale` | enum | `fitDon2Seg` | `none`, or `fitDon2Seg` to stretch or shrink the donor to fit its segment exactly. This may override other `don*` scaling. |
| `donPlace` | enum | `refsDyn` | `refsStat`: place at the start of each segment. `refsDyn`: place at the center of each segment with interpolated orientation. `deform`: deform the donor mesh to follow the curve. Very smooth, but the fallback code holds the full transformed donor for every segment, so files can get very large. |
| `donYAlign` | integer | 0 | Shifts the donor by multiples of its Y length before placing: `-1` one length left, positive to the right, `0` none. |
| `donInline` | boolean | `false` | Inline the donor in the fallback code instead of referencing it, for portability. Only works if the donor consists only of type 1 lines. |

Segment properties (`seg*`):

| Property | Type | Default | Meaning |
| --- | --- | --- | --- |
| `segSize` | unit | `100%` | Segment length. Each segment gets one donor instance. Give it in ldu, mm or as a percentage of `donYSize`. Mind the file size with `deform`. |
| `segSizeTol` | unit | `5%` | Allowed segment scaling to fill the rest of the path. E.g. segment size 10 on a path of 111 gives 11 segments, and the remaining 1 is spread by scaling. |
| `segsCnt` | integer | 0 | Fixed number of segments. `0` is unlimited. A non-zero value fills only part of the path, leaving room for other skins. |
| `segsGrp` | integer | 0 | `0`: skins fill their space in line order. Non-zero: skins with the same number alternate their segments, e.g. for colour patterns. |
| `segsMaxMerge` | integer | 1 | Merge straight-line segments into one to reduce donor placements. Only useful with final scaling, otherwise gaps appear. |
| `segsMrgAng` | float | 0.0 | Max angle in degrees for two segments to count as in line. `0.0` uses the built-in default. A large angle can cause alignment problems. |
| `segsEdgeDelKind` | enum | `keepFirstLeft` | Overlapping conditional lines with `deform`: `keepFirstLeft`, `keepLastRight` or `keepAll`. |

### PATH_LENGTH

Constrains the path length and/or names the real-life library part for a maximum length. With several, the constraint closest to the true length wins.

```
0 !LDCAD PATH_LENGTH [lenTarget=50mm] [lenMargin=2%] [partName=some.dat] [partDescr=50 mm pneuhose]
```

| Property | Type | Meaning |
| --- | --- | --- |
| `lenTarget` | unit | Maximum path length this meta applies to. |
| `lenMargin` | unit | Allowed deviation (ldu, mm or percent of `lenTarget`), e.g. for stretchable parts. |
| `partName` | ldrawRef | Static LDraw part for matching paths. Never loaded currently, so it need not exist. |
| `partDescr` | string | Description of `partName`. Currently unused. |

## Spring content

Spring metas define a part with a movable spring. A spring needs at least one `SPRING_SECTION`.

```
0 !LDCAD SPRING_POINT [group=start] [posOri=0 24 0 1 0 0 0 1 0 0 0 1]
0 !LDCAD SPRING_CAP [group=start] [color=16] [posOri=0 24 0 1 0 0 0 1 0 0 0 1] [part=3005.dat]
0 !LDCAD SPRING_ANCHOR [group=start] [posOri=0 48 0 1 0 0 0 1 0 0 0 1]
0 !LDCAD SPRING_SECTION [windingCnt=5] [proportion=1]
```

| Meta | Properties | Notes |
| --- | --- | --- |
| `SPRING_POINT` | `group` (`start` bottom, `end` top), `posOri` | At most two points, one per group. The spring connects them. |
| `SPRING_CAP` | `group`, `color` (default 16), `posOri`, `part` | Static part at the start or end. Use a single part for render speed. |
| `SPRING_ANCHOR` | `group`, `posOri` | Custom center and orientation for a group. One per group type. |
| `SPRING_SECTION` | `windingCnt` (float, 5.0), `proportion` (integer, 1) | Wire appearance for part of the spring. |

`proportion` splits the available length between sections. `0` winds the wire tightly, and its length then depends on the winding count and wire thickness. Otherwise the length left after the zero-proportion sections is divided by the sum of all proportions, times this section's value. Example: spring length 100, four sections with proportions 2, 1, 1, 1: lengths 40, 20, 20, 20.

## Template files

Templates are plain LDraw snippets you drag from the part bin into a model like any part. They need no extra format.

- Add them by adding a **template location** in the **Prefs/LDraw** menu and saving LDraw files there.
- Only single content (non-MPD) LDraw files can be templates.
- Only supported line types are copied/inlined when a template is used.
- A template appears in the part bin only if its header information matches one of the default template group files. For many templates, create custom `.pbg` files ([part-bin](../part-bin/SKILL.md)).
- Path and spring parts are templates too. Create them yourself with **file/new...** to start a standalone path or spring file.

## Donor files

Donors are LDraw part (`.dat`) files used while generating path content. Creating one is the same as creating an (un)official part or primitive.

- LDCad finds them through the normal LDraw search locations.
- Keep them in their own folder. Add that folder in **Prefs/LDraw** with the special `donor` location type. The default donors folder in the configuration location is added to the search locations automatically.
- With the `deform` placement, think about conditional lines (type 5): they can make the generated file very large for little visual gain.
- The default LDCad donors carry explanatory comments.

## Pitfalls

- Never hand-edit content after a `GENERATED` meta. LDCad rewrites it on save.
- A `GENERATED` meta with `master` lets the master's generator delete the whole subfile.
- `segsMaxMerge` above 1 without final scaling leaves gaps.
- `deform` placement puts the full transformed donor into the fallback code for every segment, so files grow fast.
- Give each path or spring anchor, and each spring point, a different `group` value (`start` or `end`). The docs do not allow two with the same one.

## Source docs

Verbatim copies, for details not covered above:

- [meta-content.md](references/meta-content.md)
- [meta-path.md](references/meta-path.md)
- [meta-spring.md](references/meta-spring.md)
- [templates.md](references/templates.md)
