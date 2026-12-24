from ldraw.connection_types import METADATA_SOURCES, ConnectionKind, connections_compatible

from ldraw_shadow.generator import generate_selected
from ldraw_shadow.library import open_parts
from ldraw_shadow.shadow_file import pack, work_copy


def cylinders(parts, code, kind, radius):
    return [
        f
        for f in parts.connections(code)
        if f.source in METADATA_SOURCES and f.kind is kind and f.profile.sections[0].radius == radius
    ]


def test_neckwear_distinguishes_the_torso_post_from_the_head_base(ldraw_dir, official_shadow, tmp_path):
    work = work_copy(official_shadow, tmp_path / "shadow")
    neckwear = {"30091": (6, 4), "92590": (6, 2), "26073p01": (6, 3), "30133": (8, 2.13), "6132": (8, 3)}
    assert all(r.status == "written" for r in generate_selected(ldraw_dir, work, neckwear))
    parts = open_parts(ldraw_dir, [pack(work)])
    (post,) = cylinders(parts, "973", ConnectionKind.PIN, 6)
    (base,) = cylinders(parts, "3626b", ConnectionKind.PIN, 8)
    (airtanks,) = cylinders(parts, "3838", ConnectionKind.PIN_HOLE, 6)
    (scuba,) = cylinders(parts, "30091", ConnectionKind.PIN_HOLE, 6)
    assert scuba.profile == airtanks.profile
    for code, (radius, depth) in neckwear.items():
        (opening,) = cylinders(parts, code, ConnectionKind.PIN_HOLE, radius)
        assert opening.position == post.position and opening.axis.y == -1
        assert opening.profile.caps == "none" and not opening.profile.centered
        assert opening.profile.sections[0].length == depth
        assert connections_compatible(opening, post) == (radius == 6)
        assert connections_compatible(opening, base) == (radius == 8)
    assert {r.status for r in generate_selected(ldraw_dir, work, neckwear)} == {"covered"}


def test_accessory_pins_start_at_the_shoulder_even_if_the_origin_is_the_tip(ldraw_dir, official_shadow, tmp_path):
    work = work_copy(official_shadow, tmp_path / "shadow")
    pins = {
        "14045": (0, 5.625),
        "33322": (0, 6.5),
        "1613": (0, 5),
        "96487": (0, 5.5),
        "96491": (0, 5.5),
        "94725": (-5.5, 5.5),
        "98393h": (-5.7, 5.7),
    }
    assert all(r.status == "written" for r in generate_selected(ldraw_dir, work, pins))
    parts = open_parts(ldraw_dir, [pack(work)])
    (opening,) = cylinders(parts, "92257", ConnectionKind.PIN_HOLE, 2)
    for code, (y, length) in pins.items():
        (pin,) = cylinders(parts, code, ConnectionKind.PIN, 2)
        assert (pin.position.x, pin.position.y, pin.position.z) == (0, y, 0)
        assert pin.axis.y == 1 and pin.profile.caps == "one"
        assert pin.profile.sections[0].length == length
        assert connections_compatible(opening, pin) and connections_compatible(pin, opening)
    assert {r.status for r in generate_selected(ldraw_dir, work, pins)} == {"covered"}


def test_skip_loose_or_obstructed_neckwear_and_unrelated_cylinders(ldraw_dir, official_shadow, tmp_path):
    work = work_copy(official_shadow, tmp_path / "shadow")
    codes = ["522", "60749", "10052", "15428", "70501a", "69858", "7052", "70278"]
    assert {r.status for r in generate_selected(ldraw_dir, work, codes)} == {"missing"}
    assert {r.status for r in generate_selected(ldraw_dir, work, ["25376", "96483"])} == {"kept"}
    for code in ("25376", "96483"):
        path = work / "parts" / f"{code}.dat"
        assert path.read_bytes() == (official_shadow / "parts" / path.name).read_bytes()


def test_both_backpack_positions_inherit_one_opening(ldraw_dir, official_shadow, tmp_path):
    work = work_copy(official_shadow, tmp_path / "shadow")
    codes = ["30158", "30158c01", "30158a"]
    results = generate_selected(ldraw_dir, work, codes)
    assert [r.status for r in results] == ["covered", "covered", "written"]
    parts = open_parts(ldraw_dir, [pack(work)])
    for code in codes:
        (opening,) = cylinders(parts, code, ConnectionKind.PIN_HOLE, 6)
        assert opening.connection_provenance.archive_member == "parts/30158a.dat"
        assert opening.profile.sections[0].length == 2.5
