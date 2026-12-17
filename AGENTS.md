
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

## Commands

- `uv run pytest -q`: run the tests. They need the local `data/ldraw` and `data/offLibShadow`.
- `uv run ldraw-shadow generate CODE...`: write shadow files for the given codes (e.g. `s/1751s01`) into `work/offLibShadow`, a merged working copy of `data/offLibShadow`. Existing shadow files are never overwritten. Afterwards `work/offLibShadow.csl` is repacked to match, ready for LDCad.
- `uv run ldraw-shadow generate --all`: the same for every candidate part and subpart, in 8 worker processes. Candidates are the files that use, directly or through subfiles, a primitive some rule needs; no rule can apply to the others. They run in dependency levels (a file only after the candidates it uses), so nothing duplicates what a file inherits. Prints what was written, partial and disagreeing outcomes, and how many files inherit from generated files.
- Each part gets one status: `written`; `agrees`, `partial` or `disagrees` when it already has authored receptacles, own or inherited (the rule proposes exactly them, only some of them, or some that are not there); `kept` (an existing shadow file without them is left alone); `no rule`; `error`. A `disagrees` means a rule is wrong: fix the rule, never the official data. A `partial` means the rule misses receptacles of that kind of part (holes, studless areas), so its files for similar parts are incomplete but correct.
- Receptacles are compared by shape: any authored stud-sized female cylinder (round or square, radius 6, not centered). pyldraw3 files brick undersides and stud-sized through-holes under pin holes.
- Rules live in `ldraw_shadow/rules.py` and are registered in `RULES` (`ldraw_shadow/generator.py`) with the primitive they need. A rule reads geometry only and returns `None` unless it explains the part completely; each new rule is tested against official shadow files it should reproduce.
- Performance: give pyldraw3 shadow libraries as a zip/`.csl`, not a folder. For a folder it scans the directory listing on every missing file, which made runs ~1.7x slower.
