# Spring content metas

Spring content metas are used to define parts which include a movable spring inside a dedicated subfile. Based upon a collection of **0 !LDCAD SPRING\_** lines LDCad will be able to generate many kinds of spring oriented parts for use in your models. In order to also view those models correctly in other LDraw viewer/editor software a generated meta can be used to add plain LDraw fallback code to the subfile.

## The spring point meta

The spring point meta is used to define at most two points using different group settings. These are the points the generated spring will connect using one or more section metas.

Point metas must only be used in the header and optionally kept grouped together.

**Example**

    0 !LDCAD SPRING_POINT [group=start] [posOri=0 24 0 1 0 0 0 1 0 0 0 1]

**Properties**

| Property | Type | Default | Description |
|---|---|---|---|
| group | enum |   | Group is used to assign this point to one of the automatic LDCad groups available for spring parts. It must be set to one of the following: **start**: This point represents the start or bottom of the spring. **end**: This point represents the end or top of the spring. It is not allowed to set group to something another point is already set to. |
| posOri | LDraw matrix |   | Position and location of this spring point. |

## The spring cap meta

The cap meta is used to add static part(s) to ether the start or end of the spring oriented part.

**Example**

    0 !LDCAD SPRING_CAP [group=start] [color=16] [posOri=0 24 0 1 0 0 0 1 0 0 0 1] [part=3005.dat]

**Properties**

| Property | Type | Default | Description |
|---|---|---|---|
| group | enum |   | Group is used to assign this cap to one of the automatic LDCad groups available for spring parts. It must be set to one of the following: **start**: This cap connects to the start or bottom of the spring. **end**: This cap connects to the end or top of the spring. |
| color | ldrawColNr | 16 | Color to use for this cap part. |
| posOri | LDraw matrix |   | Position and location of this cap part. |
| part | ldrawRef |   | LDraw part to use for this cap. Can be anything but in practice it should be a single LDraw part as it might hurt render performance otherwise. |

## The spring anchor meta

The anchor meta is used to force a custom center (and orientation) for one of the spring related groups. There can only be one anchor meta per group type in any spring content subfile.

Anchor metas must only be used in the header and optionally kept grouped together.

**Example**

    0 !LDCAD SPRING_ANCHOR [group=start] [posOri=0 48 0 1 0 0 0 1 0 0 0 1]

**Properties**

| Property | Type | Default | Description |
|---|---|---|---|
| group | enum |   | Group is used to assign this anchor to one of the automatic LDCad groups available for spring parts. It must be set to one of the following: **start**: This cap connects to the start or bottom of the spring. **end**: This cap connects to the end or top of the spring. It is not allowed to set group to something another anchor is already set to. |
| posOri | LDraw matrix |   | Position and location of this anhor. |

## The spring section meta

The section meta is used to define the appearance of (part of) the spring wire connecting the two spring points. At least one section meta should be present. When multiple section metas are given the available spring length will be divided among them based on the **proportion** property.

Section metas must only be used in the header and optionally kept grouped together.

**Example**

    0 !LDCAD SPRING_SECTION [windingCnt=5] [proportion=1]

**Properties**

| Property | Type | Default | Description |
|---|---|---|---|
| windingCnt | float | 5.0 | Number of windings around the springs' Y-direction this meta should make within the available length. |
| proportion | integer | 1 | Defines the portion of the total spring length this section controls. If set to **0** the wire will be wound tightly and this section's length depends on the number of windings and wire thickness. If set to non zero the available length will be calculated by taking the leftover length (spring length minus the length used by zero proportion sections) divided by the sum of all proportion values multiplied by this meta's proportional value. For example imagine having a spring of length 100 using 4 section metas. If one of those sections uses a proportion of 2 and the other three use 1 the resulting section lengths will be: 40 (2 5ths), 20 (1 5th), 20 and 20. |
