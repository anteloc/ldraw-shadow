# Stud connection coverage

Build the working shadow library and rank parts by their use in local LDraw models.

```sh
uv run ldraw-shadow generate --all --models ../ldraw-nova/data/models-annotated
```

The generator adds missing files to `work/offLibShadow` and packs the result as
`work/offLibShadow.csl`. It keeps existing files and protects subparts used by
existing shadows. To evaluate changed rules from scratch, give `--work` a new
path such as `work/trial/offLibShadow`. The archive and reports go beside it.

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
