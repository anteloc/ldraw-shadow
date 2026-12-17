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
    assert {"s/43722as01", "s/43722bs01"} <= set(level)  # renamed wing subparts with partial tubes


def test_candidates_leave_out_files_used_by_parts_with_receptacles_of_their_own(ldraw_dir, official_shadow):
    # Plate 3 x 4 with 4 Studs in Centre: 88646 has its own receptacles, so a shadow file for its
    # subpart would give it a second set. Its printed variant 88646p05 has none and gets its own file.
    codes = {code for level in candidates(ldraw_dir, official_shadow) for code in level}

    assert "s/88646s01" not in codes
    assert {"88646p05", "s/1751s01"} <= codes


def test_direct_generation_protects_shared_subparts(ldraw_dir, work):
    assert generate_in(ldraw_dir, work, "s/88646s01").status == "kept"
    assert not (work / "parts/s/88646s01.dat").exists()


def test_a_parent_with_only_other_snaps_is_also_protected(ldraw_dir, work):
    (work / "parts/1751.dat").write_text("0 !LDCAD SNAP_CLP [radius=4] [length=8]\n")
    assert generate_in(ldraw_dir, work, "s/1751s01").status == "kept"
    assert not (work / "parts/s/1751s01.dat").exists()


def test_only_generated_sockets_can_be_supplemented(ldraw_dir, work):
    report = generate_all(ldraw_dir, work, levels=[["s/8008s01"], ["8008"]], workers=1)
    assert [o.status for o in report.outcomes] == ["written", "written"]
    assert (work / "parts/8008.dat").read_text().splitlines()[-1] == (
        "0 !LDCAD SNAP_CYL [gender=F] [caps=one] [secs=R 6 4] [pos=50 8 -50]"
    )
    assert generate_in(ldraw_dir, work, "8008").status == "covered"


def test_no_supplement_for_an_authored_subpart(ldraw_dir, work):
    (work / "parts/s/8008s01.dat").write_text("0 !LDCAD SNAP_CYL [gender=F] [secs=R 6 4] [pos=50 8 -70]\n")
    assert generate_in(ldraw_dir, work, "8008").status == "covered"
    assert not (work / "parts/8008.dat").exists()


@pytest.mark.parametrize(
    "code,base", [("4286p01", "4286"), ("4286p02", "4286"), ("6213p05", "6213"), ("27925p01", "27925")]
)
def test_copy_only_sockets_on_verified_variants(ldraw_dir, work, code, base):
    outcome = generate_in(ldraw_dir, work, code)
    assert outcome.status == "written"
    assert outcome.rule == "printed_variant"

    def sockets(path):
        return [s for s in path.read_text().splitlines() if s.startswith("0 !LDCAD SNAP_CYL")]

    assert sockets(outcome.path) == sockets(work / "parts" / f"{base}.dat")
    assert "MIRROR_INFO" not in outcome.path.read_text()


def test_ordinary_studs_without_base_edges(ldraw_dir, work):
    outcome = generate_in(ldraw_dir, work, "4739b")
    assert outcome.status == "written"
    assert "[gender=M] [caps=one] [secs=R 6 4]" in outcome.path.read_text()
    assert generate_in(ldraw_dir, work, "4739b").status == "covered"


def test_donor_with_other_snaps_is_not_copied(ldraw_dir, work):
    from ldraw_shadow.footprint import Faces
    from ldraw_shadow.variants import variant_sockets

    parts = open_parts(ldraw_dir, [work])
    assert variant_sockets(parts.geometry("45411p01"), Faces(parts), work) is None


def test_generated_top_studs_are_not_duplicated_on_a_parent(ldraw_dir, work):
    assert generate_in(ldraw_dir, work, "4739b").status == "written"
    assert generate_in(ldraw_dir, work, "s/4739s01").status == "kept"


@pytest.mark.parametrize("base", ["43722", "41770"])
@pytest.mark.parametrize("suffix", ["a", "b"])
def test_split_wings_reuse_every_socket_from_the_old_shadow(ldraw_dir, work, base, suffix):
    source = work / f"parts/s/{base}s01.dat"
    original = source.read_bytes()
    outcome = generate_in(ldraw_dir, work, f"s/{base}{suffix}s01")
    assert outcome.status == "written"
    assert outcome.rule == "wing_variant"
    assert source.read_bytes() == original
    assert outcome.path.read_text().splitlines()[-2:] == source.read_text().splitlines()[-2:]


def test_wing_donor_must_fit_the_new_geometry(ldraw_dir, work):
    source = work / "parts/s/43722s01.dat"
    source.write_text(source.read_text().replace("-10 8 20", "-10 8 -20"))
    assert generate_in(ldraw_dir, work, "s/43722as01").status == "missing"
