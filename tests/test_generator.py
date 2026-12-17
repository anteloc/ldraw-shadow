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
    assert outcome.rule == "tile_underside"
    assert outcome.path == work / "parts" / "s" / "1751s01.dat"


def test_agrees_with_the_official_shadow_file_and_writes_nothing(ldraw_dir, work):
    before = (work / "parts" / "s" / "87079s01.dat").read_bytes()

    assert generate_in(ldraw_dir, work, "s/87079s01").status == "agrees"
    assert (work / "parts" / "s" / "87079s01.dat").read_bytes() == before


def test_agrees_with_receptacles_inherited_from_a_generated_subpart(ldraw_dir, work):
    generate_in(ldraw_dir, work, "s/1751s01")

    assert generate_in(ldraw_dir, work, "1751").status == "agrees"
    assert not (work / "parts" / "1751.dat").exists()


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


def test_generate_all_does_subparts_first_and_counts_inheriting_parts(ldraw_dir, work):
    report = generate_all(ldraw_dir, work, subparts=["s/1751s01"], parts=["1751", "3005"], today=TODAY)

    assert [(o.code, o.status) for o in report.outcomes] == [
        ("s/1751s01", "written"),
        ("1751", "agrees"),
        ("3005", "no rule"),
    ]
    assert report.inheriting == ["1751"]


def test_candidates_are_the_files_that_use_a_primitive_some_rule_needs(ldraw_dir):
    subparts, parts = candidates(ldraw_dir)

    assert {"s/1751s01", "s/87079s01"} <= set(subparts)
    assert {"1751", "3031", "3001"} <= set(parts)  # 3001 through s/3001s01
    assert not {"3005", "3024"} & set(parts)  # no open stud tubes anywhere in their tree
    assert not any(code.startswith("s/") for code in parts)
