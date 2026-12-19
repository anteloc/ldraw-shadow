# Stud connection coverage

Build the working shadow library and rank parts by their use in local LDraw models.

```sh
uv run ldraw-shadow generate --all --models ../ldraw-nova/data/models-annotated
```

The generator adds missing files to `work/offLibShadow` and packs the result as
`work/offLibShadow.csl`. It keeps existing files and protects subparts used by
existing shadows. To evaluate changed rules from scratch, give `--work` a new
path such as `work/trial/offLibShadow`. The archive and reports go beside it.

## Generate selected parts

Pass part codes to try the same rules on a small set. Include the base and
its assembly together so the assembly can inherit the new sockets.

```sh
uv run ldraw-shadow generate 4508 4508c01 4223 2046 24307p01
uv run ldraw-shadow generate s/92262s02 92262 92263 30516 17454 4336
```

The second command adds the socket at the base of a hollow door hinge.
Both doors inherit it through intermediate subparts. The turntable, windscreen
and bed use pin rows or tube grids with unusual depths. The generator checks
the supporting walls and the clearance to the roof of each socket.

For parts with a recessed pair of sockets or a tube that continues into the
body, try the rotor, tipper end, leaves, crystal and telephone.

```sh
uv run ldraw-shadow generate s/2906s01 2906 30022 10884 30213 4610 4610c01
```

The rotor inherits two sockets from each copy of its blade. The generator
measures the opening at the blade, even though the hub extends below it.
For closed tubes it follows the bore to the cap. For a grid below a sloping
roof it uses the shortest clearance across the grid. These checks use the
local LDraw library and require no extra software.

The generator checks shared geometry before reusing a turntable or printed
part's sockets. It measures stepped holes and checks each row of studs at
its own height on stairs and slides. A second run reports `covered` for
parts that now have sockets. Selected runs repack the archive and leave
`missing.tsv` and `coverage.tsv` at their last full-run values.

## What to check first

Filter `coverage.tsv` by `missing`, then review `studs-only` for parts that
should also have underside sockets. Rows are ranked by the number of distinct
`.mpd` and `.ldr` files using a part. Each model counts once per part across
colours, copies and reachable submodels. Moved part numbers are combined.

The `studs` and `sockets` columns count distinct positions and directions in
the merged metadata, including inherited connections. A zero can be correct.
For example, many baseplates have studs only.

| Status | Meaning |
| --- | --- |
| `generated`, `inherited` | Added connections come from the part itself or from a file it uses. |
| `existing` | The original library already supplies sockets. |
| `kept` | An existing part shadow was preserved and no stud socket was detected. |
| `missing` | The geometry suggests a possible gap in the stud connections. |
| `studs-only` | Studs were detected without sockets or an upright underside tube. |
| `other`, `no-stud-evidence` | Only other connectors were detected, or no stud evidence was found. |
| `deferred` | Minifig, train, electric, animal or motor parts outside the current focus. General rules can still cover some of them. |
| `unresolved` | The local library could not resolve the part. |

`model-issues.txt` records input problems that can affect the inventory.
The separate `missing.tsv` lists unsolved generator candidates across the
library, including subparts and files absent from the models. It is also
produced when `--models` is omitted.
