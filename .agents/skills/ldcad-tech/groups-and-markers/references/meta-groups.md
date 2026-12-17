# LDCad tool and grouping metas

## Tool metas

### The marker meta

Markers can be used to help align weirdly shaped things. You can also use them to help rotate selections.

**Example**

    0 !LDCAD MARKER [posOri=-50 -24 0 1 0 0 0 1 0 0 0 1] [lengths=30 30 30 30 30 30]

**Properties**

| Property | Type | Default | Description |
|---|---|---|---|
| posOri | LDraw matrix |   | Placement matrix |
| lengths | integer array | 30 30 30 30 30 30 | neg x, pos x, neg y, pos y, neg z an pos z axis lengths. |
| isTemp | bool | false | if true the marker will be automatically removed upon next save. |
| name | string |   | The optional name for this marker. |

## Grouping metas

LDCad supports nested recursive grouping of LDraw content. This means you can create groups of parts and or other groups even if they are spread among multiple (recursively used) LDraw files. To make this possible LDCad maintains several grouping related meta lines in models using groups.

### The group definition meta

This meta will define the presence of a group inside a LDraw file. Each group must have a group definition meta in every LDraw file containing group member items. This meta should only be used in the header of LDraw files.

**Example**

    0 !LDCAD GROUP_DEF [topLevel=true] [LID=0] [GID=EjSe9B4luQa] [name=Group 1] [center=0 12 0]

**Properties**

| Property | Type | Default | Description |
|---|---|---|---|
| topLevel | boolean | true | Indicates if this is the group's top level LDraw file or not. |
| LID | integer | 0 | Integer number to uniquely identify this group definition meta within this LDraw file. This is used to keep the item references (e.g. in GROUP_NXT lines) short by not using the full GID multiple times. |
| GID | string |   | Pseudo globally unique identifier of the LDCad group this meta references to. This id needs to be globally unique as groups can be spread amongst multiple files. |
| name | string | Group n | User supplied group name, must be unique among all top level groups in this LDraw file. Default will be generated like 'Group 1', 'Group 2' etc. Only used if **toplevel** is set to true. |
| center | vector |   | Relative center to use for this group. Only used if **toplevel** is set to true. |

### The group next meta

The group next meta is used to indicate the LDraw line following this meta line should be added to one or more LDCad groups. If the next line is not supported in LDCad grouping the meta it self will be ignored.

**Example**

    0 !LDCAD GROUP_NXT [ids=0] [nrs=2]

**Properties**

| Property | Type | Default | Description |
|---|---|---|---|
| ids | integer list |   | A LID reference to a local group's definition meta for each group this item is a member of. |
| nrs | integer list |   | The index of this item inside the refrenced group's member list for each value of the ids list. These indexes are only used for sorting during loading so the used numbers might not be the same after the next save. Should have the same amount of elements as the id property. |

### The group object meta

The group object meta is used to group non saved LDCad specific content (e.g. auto groups like the path start and end points). It is almost identical to the GROUP_NXT meta but should only be used in the header of LDraw files.

**Example**

    0 !LDCAD GROUP_OBJ [ids=0] [nrs=2] [refName=Path start]

**Properties**

| Property | Type | Default | Description |
|---|---|---|---|
| ids | integer list |   | See GROUP_NXT |
| nrs | integer list |   | See GROUP_NXT |
| refName | enum |   | Name of the referenced object. |
