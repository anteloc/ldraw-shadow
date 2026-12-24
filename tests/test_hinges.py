from ldraw.connection_metadata import parse_ldcad_text
from ldraw.connection_types import METADATA_SOURCES, ConnectionKind, ConnectionRole, connections_compatible

from ldraw_shadow.footprint import Faces
from ldraw_shadow.generator import generate_selected
from ldraw_shadow.hinges import click_hinge
from ldraw_shadow.library import open_parts
from ldraw_shadow.shadow_file import pack, work_copy


def hinges(parts, code):
    return [f for f in parts.connections(code) if f.source in METADATA_SOURCES and f.kind is ConnectionKind.HINGE]


def xyz(point):
    return point.x, point.y, point.z


def test_panes_rotate_on_their_tabs_in_existing_frames(ldraw_dir, official_shadow, tmp_path):
    work = work_copy(official_shadow, tmp_path / "shadow")
    codes = ["60602", "4034"]
    results = generate_selected(ldraw_dir, work, codes)
    assert all(r.status == "written" and r.rule == "window_pane" for r in results)
    parts = open_parts(ldraw_dir, [pack(work)])
    for pane, frame, group, span, center in (
        ("60602", "60593", None, 60, (0, 33.5, -5)),
        ("4034", "6556", "win-1-4-3", 72, (0, 34, -4)),
    ):
        (pin,) = hinges(parts, pane)
        (seat,) = [f for f in hinges(parts, frame) if f.group == group]
        assert pin.group == group and pin.profile.sequence == (span,)
        assert pin.profile.radius == 2 and pin.profile.first_role is ConnectionRole.MALE
        assert xyz(pin.position) == xyz(seat.position) == center
        assert pin.axis == seat.axis and connections_compatible(pin, seat)
    assert {r.status for r in generate_selected(ldraw_dir, work, codes)} == {"covered"}


def test_click_hinges_align_with_the_authored_fingers(ldraw_dir, official_shadow, tmp_path):
    work = work_copy(official_shadow, tmp_path / "shadow")
    codes = ["30394", "47508", "51482", "53923", "30625", "92092"]
    results = generate_selected(ldraw_dir, work, codes)
    assert all(r.status == "written" and r.rule == "click_hinge" for r in results)
    parts = open_parts(ldraw_dir, [pack(work)])
    (single,) = hinges(parts, "30364")
    (dual,) = hinges(parts, "30396")
    for code, positions in (
        ("30394", [(0, 0, 0)]),
        ("47508", [(0, 0, 0)]),
        ("51482", [(0, 0, -20)]),
        ("53923", [(0, 0, -10)]),
        ("30625", [(0, 2, 20)]),  # each mirrored subpart supplies one finger
        ("92092", [(-20, -2, 24), (20, -2, 24)]),
    ):
        snaps = hinges(parts, code)
        assert sorted(xyz(f.position) for f in snaps) == positions
        for snap in snaps:
            template, mate = (single, dual) if code == "53923" else (dual, single)
            assert snap.group == template.group == "lckHng"
            assert snap.profile == template.profile
            assert snap.axis.x == 1 and connections_compatible(snap, mate)
    assert {r.status for r in generate_selected(ldraw_dir, work, codes)} == {"covered"}


def test_windscreen_inherits_both_mirrored_hinges_once(ldraw_dir, official_shadow, tmp_path):
    work = work_copy(official_shadow, tmp_path / "shadow")
    parent, half = generate_selected(ldraw_dir, work, ["30298", "s/30298s01"])
    assert half.status == "written" and parent.status == "covered"
    assert not (work / "parts/30298.dat").exists()
    snaps = hinges(open_parts(ldraw_dir, [pack(work)]), "30298")
    assert sorted(xyz(f.position) for f in snaps) == [(-30, 2, 20), (30, 2, 20)]


def test_printed_windscreen_keeps_the_base_hinge_settings(ldraw_dir, official_shadow, tmp_path):
    work = work_copy(official_shadow, tmp_path / "shadow")
    (result,) = generate_selected(ldraw_dir, work, ["50747p01"])
    assert result.status == "written"
    parts = open_parts(ldraw_dir, [pack(work)])
    original = hinges(parts, "50747")
    printed = hinges(parts, "50747p01")
    assert len(printed) == len(original) == 2
    for snap, template in zip(printed, original, strict=True):
        assert snap.group == template.group and snap.profile == template.profile
        assert snap.position == template.position and snap.frame == template.frame


def test_skip_incomplete_scaled_and_existing_hinges(ldraw_dir, official_shadow, tmp_path):
    work = work_copy(official_shadow, tmp_path / "shadow")
    codes = ["s/30625s01", "4518b", "4036", "4448", "4862", "30372", "s/30372s01", "30365"]
    results = generate_selected(ldraw_dir, work, codes)
    assert {r.status for r in results} <= {"missing", "covered", "kept"}
    assert {r.code: r.status for r in results}["30372"] == "covered"  # two inherited, ungrouped pivots
    for code in ("30365", "s/30372s01"):
        name = f"parts/{code}.dat"
        assert (work / name).read_bytes() == (official_shadow / name).read_bytes()


def test_rotated_finger_pairs_reproduce_authored_pivots(ldraw_dir, official_shadow):
    parts = open_parts(ldraw_dir, [official_shadow])
    raw = open_parts(ldraw_dir)
    faces = Faces(raw)
    for code in ("30365", "30396", "57360"):
        lines = click_hinge(raw.geometry(code), faces)
        (snap,) = parse_ldcad_text(code, "\n".join(lines)).features
        (original,) = hinges(parts, code)
        assert snap.position == original.position and snap.axis == original.axis
        assert snap.profile == original.profile and snap.group == original.group


def test_visors_pivot_between_opposed_tabs_and_match_existing_helmets(ldraw_dir, official_shadow, tmp_path):
    work = work_copy(official_shadow, tmp_path / "shadow")
    for r in generate_selected(ldraw_dir, work, ["2447", "48489", "10908", "98129", "s/2447bs01"]):
        assert r.status != "written"
    codes = ["15446", "2447b", "30090", "46304", "61190f"]
    assert all(r.status == "written" and r.rule == "visor" for r in generate_selected(ldraw_dir, work, codes))
    parts = open_parts(ldraw_dir, [pack(work)])
    for code in codes:
        template, helmet = ("48489", "61189") if code == "61190f" else ("2447", "2446")
        (original,) = hinges(parts, template)
        (seat,) = [f for f in hinges(parts, helmet) if f.group == original.group]
        (pivot,) = hinges(parts, code)
        assert pivot.group == original.group and pivot.profile == original.profile
        assert xyz(pivot.position) == (0, 6.5 if code == "30090" else 0, 0)
        assert pivot.frame == original.frame and connections_compatible(pivot, seat)
    assert {r.status for r in generate_selected(ldraw_dir, work, codes)} == {"covered"}
