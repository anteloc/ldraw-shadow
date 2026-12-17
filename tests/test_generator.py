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
    assert outcome.rule == "wide_underside"
    assert outcome.path == work / "parts" / "s" / "1751s01.dat"


def test_never_writes_for_a_part_that_already_has_receptacles(ldraw_dir, work):
    before = (work / "parts" / "s" / "87079s01.dat").read_bytes()

    outcome = generate_in(ldraw_dir, work, "s/87079s01")

    assert (outcome.status, outcome.detail) == ("covered", "agrees")
    assert (work / "parts" / "s" / "87079s01.dat").read_bytes() == before


def test_a_part_covered_by_a_generated_subpart_is_left_alone(ldraw_dir, work):
    generate_in(ldraw_dir, work, "s/1751s01")

    assert generate_in(ldraw_dir, work, "1751").status == "covered"
    assert not (work / "parts" / "1751.dat").exists()


def test_differences_with_existing_receptacles_are_only_noted(ldraw_dir, work):
    # Plate 3 x 2 with Hole: the official data also has a receptacle under the hole, which the rule leaves out.
    outcome = generate_in(ldraw_dir, work, "3176")

    assert (outcome.status, outcome.detail) == ("covered", "differs")
    assert not (work / "parts" / "3176.dat").exists()


def test_keeps_an_existing_shadow_file_without_receptacles(ldraw_dir, work):
    (work / "parts" / "s" / "1751s01.dat").write_bytes(b"0 // other connectors only\r\n")

    assert generate_in(ldraw_dir, work, "s/1751s01").status == "kept"
    assert (work / "parts" / "s" / "1751s01.dat").read_bytes() == b"0 // other connectors only\r\n"


def test_reports_parts_still_missing_receptacles(ldraw_dir, work):
    # Plate 1 x 1 Round with Ring 3 x 3: no receptacles anywhere, and no cell fits around its tube.
    assert generate_in(ldraw_dir, work, "7610").status == "missing"


def test_generate_all_runs_levels_in_order_and_counts_inheriting_files(ldraw_dir, work):
    report = generate_all(ldraw_dir, work, levels=[["s/1751s01"], ["1751", "3005"]], today=TODAY)

    assert [(o.code, o.status) for o in report.outcomes] == [
        ("s/1751s01", "written"),
        ("1751", "covered"),
        ("3005", "covered"),
    ]
    assert report.inheriting == ["1751"]


def test_candidates_come_in_dependency_levels(ldraw_dir, official_shadow):
    level = {code: i for i, codes in enumerate(candidates(ldraw_dir, official_shadow)) for code in codes}

    assert level["s/1751s01"] == 0 and level["1751"] == 1  # a part runs after the subpart it uses
    assert level["s/1746s02"] < level["s/1746s01"]  # ... a subpart after a subpart it uses
    assert level["10040"] < level["10040c01"] < level["10039"]  # ... and a part after parts it uses
    assert {"s/87079s01", "3031"} <= set(level)
    assert not {"3005", "3024"} & set(level)  # no stud tubes anywhere in their tree
    assert {"2356", "7825"} <= set(level)  # open tubes with fillets; cheese slope on stud3a pins


def test_candidates_leave_out_files_used_by_parts_with_receptacles_of_their_own(ldraw_dir, official_shadow):
    # Plate 3 x 4 with 4 Studs in Centre: 88646 has its own receptacles, so a shadow file for its
    # subpart would give it a second set. Its printed variant 88646p05 has none and gets its own file.
    codes = {code for level in candidates(ldraw_dir, official_shadow) for code in level}

    assert "s/88646s01" not in codes
    assert {"88646p05", "s/1751s01"} <= codes
