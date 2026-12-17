from datetime import date

import pytest

from ldraw_shadow.generator import candidates, generate, generate_all
from ldraw_shadow.library import open_parts
from ldraw_shadow.shadow_file import work_copy

TODAY = date(2026, 12, 17)


@pytest.fixture
def work(official_shadow, tmp_path):
    return work_copy(official_shadow, tmp_path / "offLibShadow")


def generate_in(ldraw_dir, work, code):
    return generate(open_parts(ldraw_dir, shadows=[work]), code, work, today=TODAY)


def test_writes_a_shadow_file_when_nothing_covers_the_part(ldraw_dir, work):
    outcome = generate_in(ldraw_dir, work, "s/1751s01")

    assert outcome.status == "written"
    assert outcome.rule == "plate_underside"
    assert outcome.path == work / "parts" / "s" / "1751s01.dat"


def test_agrees_with_the_official_shadow_file_and_writes_nothing(ldraw_dir, work):
    before = (work / "parts" / "s" / "87079s01.dat").read_bytes()

    assert generate_in(ldraw_dir, work, "s/87079s01").status == "agrees"
    assert (work / "parts" / "s" / "87079s01.dat").read_bytes() == before


def test_agrees_with_receptacles_inherited_from_a_generated_subpart(ldraw_dir, work):
    generate_in(ldraw_dir, work, "s/1751s01")

    assert generate_in(ldraw_dir, work, "1751").status == "agrees"
    assert not (work / "parts" / "1751.dat").exists()


def test_agrees_with_an_official_plate(ldraw_dir, work):
    assert generate_in(ldraw_dir, work, "3020").status == "agrees"


def test_partial_when_the_rule_misses_official_receptacles(ldraw_dir, work):
    # Plate 3 x 2 with Hole: the rule puts 4 receptacles under the studs; the official data also has
    # the stud-sized through-hole, an R 6 8 cylinder that pyldraw3 calls a pin hole.
    assert generate_in(ldraw_dir, work, "3176").status == "partial"


def test_adds_the_receptacles_a_part_does_not_inherit(ldraw_dir, work):
    # Plate 5 x 5 Round Quarter with 2 x 2 Cutout: two copies of s/8008s01 plus a tube of its own,
    # which makes one more cell on the seam between the halves.
    generate_in(ldraw_dir, work, "s/8008s01")

    outcome = generate_in(ldraw_dir, work, "8008")

    assert outcome.status == "written"
    assert [line for line in outcome.path.read_text().splitlines() if "!LDCAD" in line] == [
        "0 !LDCAD SNAP_CYL [gender=F] [caps=one] [secs=R 6 4] [pos=50 8 -50]"
    ]
    assert generate_in(ldraw_dir, work, "8008").status == "agrees"


def test_disagrees_with_receptacles_that_differ_from_the_rule(ldraw_dir, work):
    snap = "0 !LDCAD SNAP_CYL [gender=F] [caps=one] [secs=R 6 4] [pos=0 8 0] [grid=C 2 C 2 20 20]\r\n"
    (work / "parts" / "s" / "1751s01.dat").write_text(snap)

    assert generate_in(ldraw_dir, work, "s/1751s01").status == "disagrees"


def test_keeps_an_existing_shadow_file_without_receptacles(ldraw_dir, work):
    (work / "parts" / "s" / "1751s01.dat").write_bytes(b"0 // other connectors only\r\n")

    assert generate_in(ldraw_dir, work, "s/1751s01").status == "kept"
    assert (work / "parts" / "s" / "1751s01.dat").read_bytes() == b"0 // other connectors only\r\n"


def test_reports_parts_no_rule_explains(ldraw_dir, work):
    assert generate_in(ldraw_dir, work, "3005").status == "no rule"


def test_generate_all_runs_levels_in_order_and_counts_inheriting_files(ldraw_dir, work):
    report = generate_all(ldraw_dir, work, levels=[["s/1751s01"], ["1751", "3005"]], today=TODAY)

    assert [(o.code, o.status) for o in report.outcomes] == [
        ("s/1751s01", "written"),
        ("1751", "agrees"),
        ("3005", "no rule"),
    ]
    assert report.inheriting == ["1751"]


def test_candidates_come_in_dependency_levels(ldraw_dir):
    level = {code: i for i, codes in enumerate(candidates(ldraw_dir)) for code in codes}

    assert level["s/1751s01"] == 0 and level["1751"] == 1  # a part runs after the subpart it uses
    assert level["s/1746s02"] < level["s/1746s01"]  # ... a subpart after a subpart it uses
    assert level["10040"] < level["10040c01"] < level["10039"]  # ... and a part after parts it uses
    assert {"s/87079s01", "3031"} <= set(level)
    assert not {"3005", "3024"} & set(level)  # no open stud tubes anywhere in their tree
