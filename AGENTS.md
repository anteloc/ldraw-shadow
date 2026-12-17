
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
- `uv run ldraw-shadow generate CODE`: write the shadow file for `CODE` (e.g. `s/1751s01`) into `work/offLibShadow`, a merged working copy of `data/offLibShadow`. Existing shadow files are never overwritten.
- Rules live in `ldraw_shadow/rules.py`. A rule returns `None` unless it explains the part completely; each new rule is tested against official shadow files it should reproduce.
