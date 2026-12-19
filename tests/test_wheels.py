from ldraw.connection_types import ConnectionKind, connections_compatible

from ldraw_shadow.generator import generate_all, generate_selected
from ldraw_shadow.library import open_parts
from ldraw_shadow.shadow_file import pack, work_copy


def mounts(parts, code):
    return [
        f for f in parts.connections(code) if f.kind is ConnectionKind.GENERIC and (f.group or "").startswith("rim")
    ]


def test_shortcuts_supply_compatible_wheel_and_tyre_mounts(ldraw_dir, official_shadow, tmp_path):
    work = work_copy(official_shadow, tmp_path / "shadow")
    codes = ["50951", "50944p01", "50944", "3482", "3483", "3634"]
    results = generate_selected(ldraw_dir, work, codes)
    assert all(r.status == "written" and r.rule == "wheel_mount" for r in results)
    parts = open_parts(ldraw_dir, [pack(work)])
    rims = mounts(parts, "50944") + mounts(parts, "51719")  # alias of the printed wheel
    tyre = mounts(parts, "50951")
    assert len(tyre) == len(rims) == 2
    for rim in rims:
        assert sum(connections_compatible(rim, t) for t in tyre) == 1
        assert rim.axis.z == -1
    (other,) = mounts(parts, "3482")
    assert not any(connections_compatible(other, t) for t in tyre)
    for code in ("3483", "3634"):
        (bead,) = mounts(parts, code)
        assert connections_compatible(other, bead)
        assert other.position == bead.position and other.frame == bead.frame
    assert {r.status for r in generate_selected(ldraw_dir, work, codes)} == {"covered"}


def test_parallel_and_separate_runs_generate_identical_pairs(ldraw_dir, official_shadow, tmp_path):
    batch = work_copy(official_shadow, tmp_path / "batch")
    single = work_copy(official_shadow, tmp_path / "single")
    codes = ["50944", "50951"]
    report = generate_all(ldraw_dir, batch, levels=[codes], workers=2)
    assert [r.status for r in report.outcomes] == ["written", "written"]
    for code in reversed(codes):
        (result,) = generate_selected(ldraw_dir, single, [code])
        assert result.status == "written"
        assert result.path.read_bytes() == (batch / "parts" / f"{code}.dat").read_bytes()


def test_no_mount_for_clashing_loose_or_offset_shortcuts(ldraw_dir, official_shadow, tmp_path):
    work = work_copy(official_shadow, tmp_path / "shadow")
    # 51011 overlaps 50944, 61254 is loose on 13971 and 23798 sits off centre on 15038.
    results = generate_selected(ldraw_dir, work, ["51011", "13971", "15038", "2346", "55976"])
    assert {r.status for r in results} == {"missing"}


def test_no_new_group_for_an_existing_or_protected_rim(ldraw_dir, official_shadow, tmp_path):
    work = work_copy(official_shadow, tmp_path / "shadow")
    (work / "parts/50944.dat").write_text("0 // existing shadow\n")
    (work / "parts/51719.dat").write_text("0 // uses 50944p01\n")
    results = generate_selected(ldraw_dir, work, ["50951", "50944", "50944p01", "4084"])
    assert [r.status for r in results] == ["missing", "kept", "kept", "missing"]


def test_mirrored_wheel_keeps_the_pair_aligned_in_the_forks(ldraw_dir, official_shadow, tmp_path):
    work = work_copy(official_shadow, tmp_path / "shadow")
    results = generate_selected(ldraw_dir, work, ["30189c01", "30190", "6015"])
    assert [r.status for r in results] == ["covered", "written", "written"]
    wheel, tyre = mounts(open_parts(ldraw_dir, [pack(work)]), "30189c01")
    assert wheel.position == tyre.position and wheel.axis == tyre.axis
    assert wheel.axis.x == 1
    assert connections_compatible(wheel, tyre)
