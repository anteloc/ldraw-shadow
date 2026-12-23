# LDCad meta syntax

On this page you'll find information and the full syntax of all LDCad specific LDraw meta line types. Some generic rules about LDCad metas are:

- They all start with **0 !LDCAD**
- They all have at least one or more subtype (keywords) directly following !LDCAD
- The remaining text are (optional) parameters in the **\[option=value\]** format separated by a space.

The value part of meta parameters comes in a variety of types, namely:

| Type name | Default | Description |
|---|---|---|
| float | 0.0 | non whole number always uses '.' as decimal character no matter the os country setting. |
| integer | 0 | Whole number. |
| boolean | false | must be **true** or **false** |
| string |   | Freely given text. Allows for any non line breaking character except '\[' and '\]'. |
| enum |   | Must be one of a given collection of short strings depending on the meta using it. |
| ldrawRef |   | A reference to another LDraw file using the normal LDraw search method / locations etc. LDCad will automatically convert '\\ and or '/' characters to the platform specific ones upon using the file name, but will always write the value using '\\ ones. |
| ldrawColNr | 16 | 32 bit unsigned integer indicating a LDraw color number. |
| relFileName |   | A file name relative to the containing LDraw file's location. LDCad will automatically convert '\\ and or '/' characters to the platform specific ones upon using the file name. A specific variant might be forced while saving though (e.g. for LDraw files). |
| unit | 0 | float with optional unit indication. If no unit is specified LDraw coordinates will be used unless otherwise stated. Supported units are: **mm**: millimeter **%**: a percentage of another value. Can only be used if the property value allows for it. If so it will also describe what value the percentage is used on. |
| *typeName* array | n type defaults | N number of values separated by the space ' ' character. Arrays are often used to load a fixed number of options in one go. The order of values can therefor be very specific. |
| *typeName* list | n type defaults | N number of values separated by a comma ',' character. No real difference with array values except each value in the sequence is considered a standalone 'record' so removing any value will not change the meaning of the combined value. |
| LDraw matrix | 0 0 0 1 0 0 0 1 0 0 0 1 | LDraw style position vector and 3x3 matrix notation to be used to construct a 4x4 matrix. |
| 3x3 matrix | 1 0 0 0 1 0 0 0 1 | Orientation matrix in the same order as the last nine numbers of a LDraw matrix. |
| vector | 0 0 0 | X, Y and Z float values to be used as a vector. |

The default is only used / applied if the parameter using it hasn't got one of it's own.
