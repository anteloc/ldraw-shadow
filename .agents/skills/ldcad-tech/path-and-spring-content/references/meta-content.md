# Content (management) metas

LDCad maintains a number of metas to keep track of extra LDCad specific information inside a LDraw (sub) file.

## The script meta

The script meta is used to link a lua script file with a LDraw (sub)file. This meta must only be used in the header and currently only a single instance is allowed per subfile.

**Example**

    0 !LDCAD SCRIPT [source=5580.lua]

**Properties**

| Property | Type | Default | Description |
|---|---|---|---|
| source | relFileName |   | Relative file name of the lua script file you want to use with this model. |

## The content meta

The content meta is used to inform LDCad it should threat the LDraw content of this subfile in a special (non model) way. Its list of properties depend on the kind of content (indicated by the type property). This meta must be used in the header.

**Example**

    0 !LDCAD CONTENT [type=path] [addFallBack=default] [looped=false] [displayKind=mm] [curveStep=0] [displayLenCor=0]

**Properties**

| Property | Type | Default | Description |
|---|---|---|---|
| type | enum |   | The content type must be ether **path** or **spring**. |
| addFallBack | enum |   | Must be one of the following: **default**: use the content/file location depended default. **never**: don't add or remove fallback content to / form the file. **always**: update / add fallback code whenever the file is saved. This is the default for normal locations. **remove**: don't add fallback content and remove any existing code when saving. This is the default for template locations. |
| **Path specific properties** | | | |
| looped | boolean | false | Indicates if the path should loop upon it self or maintain a start and end point. |
| displayKind | enum | mm | Used to set the display unit, must be one of the following: **mm**: millimeters. **segs**: segments. **links**: links (uses same value as segments). |
| curveStep | float | 0.0 | Used to set the internal curve resolution. Changing this value is only useful when constructing tings made out of static non bendable segments, e.g. a technic chain. In such a case setting this value to the length of the segment part will result in perfect placement of e.g. the chain links. Otherwise you might see placement problems as the internal generator rounds everything to n times the resolution length which might slight differ from the segment curve length. **0.0** indicates the default should be used. |
| displayLenCor | integer | 0 | Correction to be applied when calculating the total path length. Must be given in the displayKind unit. Could be used to e.g. add the length of the cap parts to the generated path length. |
| **Spring specific properties** | | | |
| cRes | integer | 16 | Cylindrical resolution of the coil to use for (OpenGL) rendering. |
| cResLD | integer | 16 | Cylindrical resolution of the coil to use in the generated LDraw mesh. |
| cDia | unit | 8.0 | Inner diameter of the coil. |
| cRoll | float | 0.0 | Roll around the Y-axis to be applied to the coil in degrees. |
| wRes | integer | 8 | Cylindrical resolution of the wire to use for (OpenGL) rendering. |
| wResLD | integer | 8 | Cylindrical resolution of the wire to use in the generated LDraw mesh. |
| wDia | unit | 2.0 | Diameter of the wire. |
| wCol | ldrawColNr | 16 | Wire color |
| sepMesh | boolean | false | Indicates if the wire should be separated from the main spring content even if it's using color 16. If false it will only be separated if a non color 16 is used. |

## The generated meta

The generated meta is used to indicate all content following is maintained by one of LDCad fallback generators. This means that whole section of LDraw code might be replaced / removed when saving the file inside LDCad. It is therefor not recommended to manual edit the content in question.

**Example**

    0 !LDCAD GENERATED [generator=LDCad 1.4b]

or the slave variant:

    0 !LDCAD GENERATED [generator=LDCad 1.4b] [master=pump.ldr]

**Properties**

| Property | Type | Default | Description |
|---|---|---|---|
| generator | string |   | Version string of the program which created the following content last. The string is basically just FYI as it currently not used during loading at all. |
| master | ldrawRef |   | If this generated block is needed by another generated block (e.g. the spring mesh part of shock absorber spring content.) a reference to the master content must be given in this parameter. If a master is set this whole subfile will be managed by the content generator of the manager meaning it might be completely removed including any lines (up to and including **0 FILE**) above the generator meta it self. The master content must reside in the same MPD. |
