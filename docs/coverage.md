# Connection coverage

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

To try a shared helmet socket, the beehive, a cockpit and a sound brick, run

```sh
uv run ldraw-shadow generate s/30124bs01 30124b 30124bp51 35574 47406 3677 3677c01
```

Both helmets inherit one socket from the same subpart. The generator locates
the socket inside the shell and checks clearance for the head below it. The
beehive also fits a minifigure head, with the socket 16 LDU below the origin.
On the cockpit and sound brick, the generator checks each opening for support
around the stud and clearance up to the roof. It leaves out loose edges and
blocked positions.

The generator checks shared geometry before reusing a turntable or printed
part's sockets. It measures stepped holes and checks each row of studs at
its own height on stairs and slides. A second run reports `covered` for
parts that now have sockets. Selected runs repack the archive and leave
`missing.tsv` and `coverage.tsv` at their last full-run values.

## Wheel rims and tyres

Include both sides of a mount when generating selected parts.

```sh
uv run ldraw-shadow generate 50944 50944p01 50951 3482 3483 3634
```

Tyre `50951` fits both `50944` and its printed version `50944p01`. The latter
also supplies the mount for alias `51719`. Rim `3482` accepts both `3483`
and `3634`. Generating one part at a time works too. LDCad needs the matching
mount on both parts to snap them together.

The generator looks for an official assembly that places the rim and tyre at
the same centre and orientation. It measures the gap between their surfaces
at 1 LDU intervals along the axle. It skips pairs with more than 0.5 LDU of
overlap or fewer than two close samples on either side of the centre.
Each rim gets its own `SNAP_GEN` group. A tyre can belong to several groups.
Existing shadows, including wheels with other connectors, stay unchanged.
The CLI uses only the local libraries for these checks.

## Window panes and click hinges

```sh
uv run ldraw-shadow generate 60602 4034 30394 47508 50747p01
uv run ldraw-shadow generate s/30298s01 30298 s/54662s01 54662 30625
```

Pane `60602` pivots between its rounded tabs in frame `60593`. Train window
glass `4034` has side pins that fit frames `4033` and `6556`. The generator
checks the shape, spacing and direction of both tabs. It skips panes such
as `4862` that lack a clear pivot.

The buckets `30394` and `47508` take a single locking finger such as the one
on `30364`. A dual hinge needs two opposing halves on the same axis. Scaled
or incomplete fingers are skipped. The printed windscreen `50747p01` shares
the hinge geometry of `50747` and uses its original `SNAP_FGR` settings.
Those hinges have no group name. The parts fit geometrically, but pyldraw3
rejects pairing either windscreen with the named `lckHng` group on `30364`.

Include shared subparts in a selected run so their users inherit the pivots.
Each half of windscreen `30298` supplies one complete hinge. Each half of
panel `30625` supplies one finger, so the generator writes the hinge on the
assembled panel.

## What to check first

Filter `coverage.tsv` by `missing`, then review `studs-only` for parts that
should also have underside sockets. Rows are ranked by the number of distinct
`.mpd` and `.ldr` files using a part. Each model counts once per part across
colours, copies and reachable submodels. Moved part numbers are combined.

The `studs` and `sockets` columns count distinct positions and directions in
the merged metadata, including inherited connections and Duplo-sized studs
and sockets on Duplo parts. A zero can be correct. Many baseplates have
studs only. Wheel mounts and hinges affect the coverage status and leave both stud
counts unchanged. A part can appear in a model without using its mount.

| Status | Meaning |
| --- | --- |
| `generated`, `inherited` | Added studs, sockets, wheel mounts or hinges come from the part itself or from a file it uses. |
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
