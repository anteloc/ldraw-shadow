---
name: colours
description: 'How LDraw colour numbers work: main colour 16, complement/edge colour 24, ldconfig.ldr colour definitions, direct RGB colours (0x2RRGGBB) and obsolete blended (dithered) colours with their n1/n2 formulas and base RGB table. Use when resolving a colour code, inheriting colours through sub-file references, decoding direct or blended colours, or deciding which colour a line, triangle or quad should use.'
---

# Colours

Resolve LDraw colour numbers: the reserved codes `16` and `24`, official colours from `ldconfig.ldr`, direct RGB colours and obsolete blended colours. Line syntax is in [line-types](../line-types/SKILL.md). The parent [skill](../SKILL.md) has the overview.

## Colour numbers at a glance

| Code | Meaning |
| --- | --- |
| `16` | Main colour, also "current colour". Inherits the colour of the referencing line. |
| `24` | Complement colour, also "edge colour". Inherits the complement of the referencing line's colour. |
| `0x2RRGGBB` | Direct colour, an exact RGB value. |
| `256`-`511` | Blended (dithered) colour. Obsolete. |
| other | Official colour defined in `ldconfig.ldr`. |

Official colours come from Colour Definition statements in `ldconfig.ldr`. Codes `16` and `24` are reserved and must not appear in a Colour Definition. The statement itself belongs to the separate [LDraw.org Colour Definition Language Extension](https://library.ldraw.org/documentation/ldraw-file-format/article/299), which is not part of this skill. See also the LDraw Colour Chart for the LDraw to LEGO colour equivalents.

## Inheritance: 16 and 24

When file A references sub-file B with a type 1 line, B's lines that use colour 16 or 24 take their colour from that type 1 line.

```
1 4 0 0 0 1 0 0 0 1 0 0 0 1 part.dat
```

- Every colour `16` line in `part.dat` is drawn in colour `4`.
- Every colour `24` line in `part.dat` is drawn in the **complement** of colour `4`, as set in colour 4's definition.

Rules:

- Use `24` mainly on line types 2 and 5. Using it on other line types is strongly discouraged.
- Never use `24` on a type 1 line. The complement is not symmetric, so the result is undefined.
- Avoid `24` on polygons. Rendering is implementation dependent.

To resolve a colour, pass the parent's colour and complement down:

```python
def resolve(colour, parent_colour, parent_complement):
    if colour == 16:
        return parent_colour
    if colour == 24:
        return parent_complement
    return colour
```

## Direct colours

A direct colour has the form `0x2RRGGBB`, where `RRGGBB` is the exact RGB value in hexadecimal. Write the letters A-F in **upper case**.

| Code | RGB |
| --- | --- |
| `0x2008000` | (0, 128, 0), dark green |

```python
def decode_direct(code: int):
    # code is e.g. 0x2008000
    return (code >> 16) & 0xFF, (code >> 8) & 0xFF, code & 0xFF
```

- Visualisation applications must display direct colours found in patterned parts.
- Part-authoring applications should offer a graphical aid for choosing one.
- Do not use direct colours in model authoring. Model-authoring applications should favour colours from `ldconfig.ldr`.

## Blended colours (obsolete)

Blended ("dithered") colours are obsolete. No new official part contains one. Applications that supported them should keep displaying them. New applications need not support them, and should not offer them in colour pickers.

The original `ldraw.exe` drew them as a 50/50 checkerboard of two of its 16 standard colours. Modern software instead draws the average of the two colours.

Colour code to inputs (`nb` is the blended code):

```
n1 = (nb - 256) / 16
n2 = (nb - 256) mod 16
```

Inputs to colour code:

```
nb = n1 * 16 + n2 + 256
```

Blended RGB, with `(R1, G1, B1)` from colour `n1` and `(R2, G2, B2)` from colour `n2`:

```
Rb = (R1 + R2) / 2
Gb = (G1 + G2) / 2
Bb = (B1 + B2) / 2
```

The 16 original `ldraw.exe` colours (index: R, G, B):

| n | R, G, B | n | R, G, B |
| --- | --- | --- | --- |
| 0 | 51, 51, 51 | 8 | 102, 102, 88 |
| 1 | 0, 51, 178 | 9 | 0, 128, 255 |
| 2 | 0, 127, 51 | 10 | 51, 255, 102 |
| 3 | 0, 181, 166 | 11 | 171, 253, 249 |
| 4 | 204, 0, 0 | 12 | 255, 0, 0 |
| 5 | 255, 51, 153 | 13 | 255, 176, 204 |
| 6 | 102, 51, 0 | 14 | 255, 229, 0 |
| 7 | 153, 153, 153 | 15 | 255, 255, 255 |

```python
ORIGINAL = [
    (51, 51, 51), (0, 51, 178), (0, 127, 51), (0, 181, 166),
    (204, 0, 0), (255, 51, 153), (102, 51, 0), (153, 153, 153),
    (102, 102, 88), (0, 128, 255), (51, 255, 102), (171, 253, 249),
    (255, 0, 0), (255, 176, 204), (255, 229, 0), (255, 255, 255),
]

def decode_blended(nb: int):
    n1, n2 = divmod(nb - 256, 16)
    return tuple((a + b) / 2 for a, b in zip(ORIGINAL[n1], ORIGINAL[n2]))
```

## Pitfalls

- Do not look up `16` or `24` in `ldconfig.ldr`. They are reserved and always inherited.
- Do not assume the complement of a complement returns the original colour.
- Do not write lower-case hex letters in direct colours.
- This spec does not say how the integer division in `n1` rounds for codes outside 256-511. Reject or ignore such codes rather than guess.

## Source docs

Verbatim copies, for details not covered above:

- [documentation/ldraw-file-format/ldraw-file-format-specification/index.md](references/documentation-ldraw-file-format-ldraw-file-format-specification-index.md)
