from datetime import date

import pytest

from ldraw_shadow.footprint import Faces
from ldraw_shadow.generator import candidates, generate, generate_all, generate_selected, is_receptacle
from ldraw_shadow.library import open_parts
from ldraw_shadow.shadow_file import pack, work_copy
from ldraw_shadow.variants import variant_sockets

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
    # The flipper has a recessed tube that a stud cannot reach.
    assert generate_in(ldraw_dir, work, "32008").status == "missing"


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
    assert not {"3005", "3024"} & set(level)  # already use shadowed 1 x 1 subparts
    assert {"7826", "7827", "7818", "72046", "72078"} <= set(level)
    assert level["s/7126s01"] < level["7126"]
    assert "s/3070bata" not in level  # printed letter on a tile
    assert {"2356", "7825"} <= set(level)  # open tubes with fillets; cheese slope on stud3a pins
    assert level["4508"] < level["4508c01"]
    assert level["s/92262s02"] < level["92262"]
    assert level["s/92262s02"] < level["92263py0"]
    assert level["30516"] < level["30516c01"]
    assert level["17454"] < level["17454c02"]
    assert level["s/2906s01"] < level["2906"]
    assert level["4610"] < level["4610c01"]
    assert level["30213"] < level["30213d01"]
    assert {"98262", "11127", "s/777s02"} <= set(level)
    assert level["s/30124bs01"] < level["30124bp01"]
    assert level["3677"] < level["3677c01p03"]
    assert {"30171b", "4485b", "30561", "35574", "47406"} <= set(level)
    assert {"50944", "50944p01", "50951", "3482", "3483"} <= set(level)
    assert level["50944p01"] < level["51719"]
    assert level["s/30298s01"] < level["30298"]
    assert level["s/40620s01"] < level["14682"] < level["65571"]
    assert {"2994", "6580a", "u9068", "30285", "33057", "4324", "11100"} <= set(level)
    assert {"30133", "30091", "26073p01", "1613", "94725", "96491"} <= set(level)
    assert {"32210", "32213", "32225", "30090", "2447b", "61190f", "33322", "14045"} <= set(level)
    assert level["32228"] < level["76319"]
    assert level["60602"] < level["60593c01"]
    assert {"30394", "47508", "4034", "53923"} <= set(level)
    assert max(level["3482"], level["3483"]) < level["3482c01"]
    assert {"24299p01", "24307p01", "6152aps1"} <= set(level)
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


def test_mixed_includes_and_sliding_connectors_are_not_copied(ldraw_dir, work):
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


def test_turntable_reuses_only_the_shared_bases_stud_grid(ldraw_dir, work):
    report = generate_all(ldraw_dir, work, levels=[["4508"], ["4508c01"]], workers=1)
    assert [o.status for o in report.outcomes] == ["written", "covered"]
    assert report.inheriting == ["4508c01"]
    lines = (work / "parts/4508.dat").read_text().splitlines()
    assert [s for s in lines if s.startswith("0 !LDCAD")] == [
        "0 !LDCAD SNAP_CYL [gender=F] [caps=one] [secs=R 6 4] [pos=0 8 0] [grid=C 2 C 2 20 20]"
    ]
    assert not (work / "parts/s/3680s01.dat").exists()


def test_no_turntable_grid_without_the_authoritative_base(ldraw_dir, work):
    (work / "parts/3680.dat").unlink()
    assert generate_in(ldraw_dir, work, "4508").status == "missing"


def test_helmet_variants_inherit_a_single_socket_from_the_base(ldraw_dir, work):
    codes = ["30124b", "30124bp51", "s/30124bs01"]
    results = generate_selected(ldraw_dir, work, codes)
    assert [r.status for r in results] == ["covered", "covered", "written"]
    parts = open_parts(ldraw_dir, [pack(work)])
    for code in codes:
        sockets = [f for f in parts.connections(code) if is_receptacle(f)]
        assert len(sockets) == 1
        assert sockets[0].connection_provenance.archive_member == "parts/s/30124bs01.dat"


def test_rotor_inherits_both_sockets_on_each_blade(ldraw_dir, work):
    results = generate_selected(ldraw_dir, work, ["2906", "s/2906s01"])
    assert [o.status for o in results] == ["covered", "written"]
    assert not (work / "parts/2906.dat").exists()
    parts = open_parts(ldraw_dir, [pack(work)])
    sockets = [f for f in parts.connections("2906") if is_receptacle(f)]
    assert len(sockets) == 8
    assert {(f.position.x, f.position.y, f.position.z) for f in sockets} == {
        point for d in (-60, -40, 40, 60) for point in [(d, 8, 0), (0, 8, d)]
    }


def test_hollow_hinge_reaches_both_doors_and_prints_once(ldraw_dir, work):
    doors = ["92262", "92263", "92262py0", "92263py0", "92262ph1", "92263ph1"]
    codes = [*doors, "s/92262s02"]
    outcomes = generate_selected(ldraw_dir, work, codes)
    assert [o.status for o in outcomes] == ["covered"] * len(doors) + ["written"]
    assert outcomes[-1].rule == "hinge_socket"
    assert all(not (work / f"parts/{code}.dat").exists() for code in doors)
    parts = open_parts(ldraw_dir, [pack(work)])
    for code in doors:
        sockets = [f for f in parts.connections(code) if is_receptacle(f)]
        assert len(sockets) == 1
        source = "s/58381s02" if code.endswith("ph1") else "s/92262s02"
        assert sockets[0].connection_provenance.archive_member == f"parts/{source}.dat"


def test_prints_can_change_the_top_or_curved_skin_but_keep_the_socket_region(ldraw_dir, work):
    parts = open_parts(ldraw_dir, [work])
    faces = Faces(parts)
    for code, base in [
        ("1750p01", "1750"),
        ("24299p01", "24299"),
        ("24307p01", "24307"),
        ("30303pa0", "30303"),
        ("3065p06", "s/3004s01"),
        ("6152aps1", "6152a"),
        ("86500p01", "86500"),
        ("86500p02", "86500"),
        ("4742p01", "4742"),
    ]:
        lines = variant_sockets(parts.geometry(code), faces, work)
        assert lines, code
        original = (work / f"parts/{base}.dat").read_text().splitlines()
        assert lines[1:] == [
            s for s in original if "SNAP_CYL" in s and "[gender=F]" in s and ("[secs=R 6 " in s or "[secs=S 6 " in s)
        ]


def test_variant_declines_changes_at_socket_depth(ldraw_dir, work):
    parts = open_parts(ldraw_dir, [work])
    assert variant_sockets(parts.geometry("17485p01"), Faces(parts), work) is None


def test_turntable_rejects_an_out_of_bounds_grid(ldraw_dir, work):
    source = work / "parts/3680.dat"
    source.write_text(source.read_text().replace("[pos=0 8 0]", "[pos=80 8 0]"))
    assert generate_in(ldraw_dir, work, "4508").status == "missing"


def test_prints_reject_transformed_or_indirect_socket_includes(ldraw_dir, work):
    parts = open_parts(ldraw_dir, [work])
    faces = Faces(parts)
    geometry = parts.geometry("3065p06")
    (work / "parts/s/3065s01.dat").write_text("0 !LDCAD SNAP_INCL [ref=s/3004s01.dat]\n")
    for include in ("[ref=s/3004s01.dat] [pos=0 4 0]", "[ref=s/3065s01.dat]"):
        (work / "parts/3065.dat").write_text(f"0 !LDCAD SNAP_INCL {include}\n")
        assert variant_sockets(geometry, faces, work) is None
