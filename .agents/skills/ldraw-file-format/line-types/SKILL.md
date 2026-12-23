---
name: line-types
description: 'Syntax and semantics of LDraw line types 1-5: sub-file reference with 3x3 transformation matrix (1 colour x y z a b c d e f g h i file), line (2), triangle (3), quadrilateral (4) and optional line (5), plus sub-file lookup paths and polygon rules. Use when parsing or emitting geometry or part references, applying transformation matrices, checking quad winding and planarity, or implementing optional-line (control point) visibility.'
---

# Line Types 1-5

Parse and write the geometry lines of an LDraw file: sub-file references (type 1), lines (2), triangles (3), quads (4) and optional lines (5). Line types, whitespace rules, coordinate system and units are in the [parent skill](../SKILL.md). Colour numbers are in [colours](../colours/SKILL.md). Type 0 lines are in [meta-commands](../meta-commands/SKILL.md).

## Formats at a glance

| Type | Format | Fields |
| --- | --- | --- |
| 1 | `1 <colour> x y z a b c d e f g h i <file>` | 14 tokens, then the file name |
| 2 | `2 <colour> x1 y1 z1 x2 y2 z2` | 8 tokens |
| 3 | `3 <colour> x1 y1 z1 x2 y2 z2 x3 y3 z3` | 11 tokens |
| 4 | `4 <colour> x1 y1 z1 x2 y2 z2 x3 y3 z3 x4 y4 z4` | 14 tokens |
| 5 | `5 <colour> x1 y1 z1 x2 y2 z2 x3 y3 z3 x4 y4 z4` | 14 tokens |

## Type 1: sub-file reference

`x y z` is the position of the sub-file. `a b c d e f g h i` is the top-left 3x3 of a 4x4 homogeneous transformation matrix, which carries rotation and scaling. Both layouts below are equivalent. Note where the translation `x y z` sits.

```
/ a d g 0 \   / a b c x \
| b e h 0 |   | d e f y |
| c f i 0 |   | g h i z |
\ x y z 1 /   \ 0 0 0 1 /
```

Transform a point `(u, v, w)` into `(u', v', w')`:

```
u' = a*u + b*v + c*w + x
v' = d*u + e*v + f*w + y
w' = g*u + h*v + i*w + z
```

Parse a line, keeping the file name intact:

```python
def parse_type1(line: str):
    # 14 fixed tokens, then the file name, which may contain spaces
    parts = line.split(None, 14)
    colour = int(parts[1])
    x, y, z, a, b, c, d, e, f, g, h, i = map(float, parts[2:14])
    file = parts[14].strip()
    return colour, (x, y, z), (a, b, c, d, e, f, g, h, i), file
```

Rules:

- `<file>` must be a valid LDraw file name. Ignore leading and trailing whitespace. Normal token separation does not apply to it.
- Never use colour `24` on a type 1 line. The complement colour is neither unique nor symmetric (the complement of the complement of X is not necessarily X), so the result is undefined.
- There is no specified limit on sub-file nesting depth. Individual programs probably impose a practical one.

### Where sub-files are found

Search these locations, or use a full path:

- `ldraw\parts`
- `ldraw\p`
- `ldraw\models`
- the current file's directory
- a path relative to one of the above

| Kind | Stored in | Referenced as |
| --- | --- | --- |
| Sub-part | `ldraw\parts\s` | `s\subpart.dat` |
| Hi-res primitive | `ldraw\p\48` | `48\hires.dat` |

## Types 2 and 5: edge lines

Type 2 draws a line between two points. Type 5 is an **optional line**: it has two end points plus two control points. Both are typically coloured `24` (the edge colour) and are used to edge parts. Not every renderer displays them.

### Optional line visibility

Draw the line between the first two points only if the screen projections of the two control points lie on the **same side** of an imaginary line through the projections of the first two points.

```
5 24 Bx By Bz Ex Ey Ez Ax Ay Az Cx Cy Cz   -> A and C on the same side of line BE: BE drawn
5 24 Cx Cy Cz Fx Fy Fz Bx By Bz Dx Dy Dz   -> B and D on opposite sides of line CF: CF not drawn
```

This outlines the silhouette edges of curved surfaces. Pick the control points from points already in the object. They are never drawn, so they may be anywhere that gives the right side-of-line result. Colour rules are the same as for type 2.

## Types 3 and 4: polygons

Type 3 is a filled triangle, type 4 a filled quadrilateral. Rules for quads:

- Declare the points in clockwise **or** counter-clockwise order. No specific winding is required, but the order must be one or the other. Order `1 2 3 4` and `1 4 3 2` are both good. A "bow-tie" (hour-glass) order is bad.
- The four points must lie in one plane.
- Do not use three co-linear points. Reduce such a quad to a triangle.
- Do not make a concave quad. Use two or more polygons instead.

Rules for all polygons (types 3 and 4):

- Co-planar polygons may overlap only if they are the same colour, and the overlap must be minimal. Overlap hurts the rendering of transparent parts.
- Polygons may intersect, but keep intersections to a minimum for the same reason.
- Where polygons abut, share common vertices. If polygons ABCD and EGF abut along AEFB, then A and E must be the same point and F and B must be the same point. Otherwise holes show at high magnification ("dot creep" when rotating a part). Where practical, split a polygon so the vertices match, e.g. ABCD into quad AFCD plus triangle FBC.
- Do not use colour `24` on polygons. In a main file its rendering is implementation dependent and it may not render at all. In a sub-file it is configurable. Results vary between renderers.

## Pitfalls

- Treat the file name of a type 1 line as everything after the 14th token. Do not split it on spaces.
- Remember the matrix layout: `a b c` is the first **row**, and the translation is `x y z`, as in the formulas above.
- Remember -Y is up when placing a part above another one.
- Do not rely on type 2 or 5 lines being drawn by every renderer.

## Source docs

Verbatim copies, for details not covered above:

- [documentation/ldraw-file-format/ldraw-file-format-specification/index.md](references/documentation-ldraw-file-format-ldraw-file-format-specification-index.md)
