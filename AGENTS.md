
## Golden Rules (MANDATORY)

Always honour these when coding, documenting and, in general, on everything you will be producing here:

- **MAIN RULE: "works" beats everything else!**
- **KISS:** keep things simple, but not simplistic!
- **TDD:** Follow Test Driven Development best practices
- Make coding and documentation **intuitive:**
    - So **familiar** it's easy to **learn**.
    - So **simple** it's easy to **understand**.
    - So **idiomatic** it shows **how it's done**.
    - So **lean** there is **just what's needed**, no more no less.
- **Code** should be **its own documentation as much as possible**, add comments tailored for agents only when required.
- **Documentation** should be tailored to its audience, **human coders** or **agents** in this case, so **adapt your writing style** accordingly.
- **DO NOT reinvent the wheel!**
    - Follow **best practices**, in all analysis, design, implementation, testing and documenting.
    - **Ask** for **guidance** if in doubt.
- **Skills**, unless otherwise stated, should always be installed under `.agents/skills` and symlinked for other agents, like e.g. symlink under `.claude/skills`
- **README.md** landing doc at the repo root:
   - Should **always** be tailored for **human coders**, not for **agents**
   - Should **never** be edited by agents **unless** stated otherwise.

## How we work

- **Goal: add the missing shadow files.** Existing ones stay exactly as they are; fixing them is a later, separate decision.
- **The official shadow library was written by hand over many years and has errors.** It is a sanity check, not ground truth: a rule that differs from it on some files is a number to watch, not a task.
- **Optimal beats perfect.** Leave edge cases out (a rule returns `None`) rather than chase them. Note them, move on.
- **Keep runs cheap.** One full `--all` per rule change; try ideas on a sample of files first.

## Commands

- `uv run pytest -q`: run the tests. They need the local `data/ldraw` and `data/offLibShadow`.
- `uv run ldraw-shadow generate CODE...`: write shadow files for the given codes (e.g. `s/1751s01`) into `work/offLibShadow`, a merged working copy of `data/offLibShadow`. Existing shadow files are never overwritten. Afterwards `work/offLibShadow.csl` is repacked to match, ready for LDCad.
- `uv run ldraw-shadow generate --all`: the same for every candidate part and subpart, in 8 worker processes. Candidates are the files that use, directly or through subfiles, a primitive some rule needs; no rule can apply to the others. Files used by a part whose own shadow file has receptacles are left out: a file for them would give that part a second set. Candidates run in dependency levels (a file only after the candidates it uses), so nothing duplicates what a file inherits. Prints what was written, how often rules agree with the files that already had receptacles, and writes the files still missing receptacles to `work/missing.tsv`.
- Each part gets one status: `written`; `kept` (a rule applies, but an existing shadow file without receptacles is left as it is); `covered` (it already has authored receptacles, own or inherited, and is never written to; the detail says whether a rule `agrees` or `differs`); `missing` (no receptacles, no rule fits); `error`.
- Receptacles are recognised by shape: any authored stud-sized female cylinder (round or square, radius 6, not centered). pyldraw3 files brick undersides and stud-sized through-holes under pin holes.
- Rules live in `ldraw_shadow/rules.py` and are registered in `RULES` (`ldraw_shadow/generator.py`) with the primitive they need. A rule reads geometry (pyldraw3) and faces (`ldraw_shadow/footprint.py`) and returns `None` when it cannot explain the part.
- The tube primitives the rules accept are the `OPEN_TUBES` and `SOLID_PINS` lists in `ldraw_shadow/rules.py`. pyldraw3 expands group primitives (`stug4-3x3` into 9 `stud4`), so only single tube names belong there. Add a variant only after a sample shows the rule mostly agrees with the official files on parts that use it.
- Performance: give pyldraw3 shadow libraries as a zip/`.csl`, not a folder. For a folder it scans the directory listing on every missing file, which made runs ~1.7x slower.
