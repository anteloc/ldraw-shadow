from ldraw.connection_types import METADATA_SOURCES, ConnectionKind, connections_compatible

from ldraw_shadow.generator import generate_selected
from ldraw_shadow.library import open_parts
from ldraw_shadow.shadow_file import pack, work_copy


def snaps(parts, code, kind):
    return [f for f in parts.connections(code) if f.source in METADATA_SOURCES and f.kind is kind]


def xyz(v):
    return v.x, v.y, v.z


def test_axle_holes_and_pin_seats_in_wheels(ldraw_dir, official_shadow, tmp_path):
    work = work_copy(official_shadow, tmp_path / "shadow")
    codes = ["2994", "6580a", "30285", "33211", "30155", "2636"]
    results = generate_selected(ldraw_dir, work, codes)
    assert [r.code for r in results if r.status != "written"] == []
    parts = open_parts(ldraw_dir, [pack(work)])
    (axle,) = snaps(parts, "3705", ConnectionKind.AXLE)
    for code, z in (("2994", 10), ("6580a", 11)):
        (hole,) = snaps(parts, code, ConnectionKind.AXLE_HOLE)
        assert xyz(hole.position) == (0, 0, z) and abs(hole.axis.z) == 1
        assert hole.profile.centered and hole.profile.sections[0].length == 20
        assert connections_compatible(hole, axle)
    (pin,) = snaps(parts, "3673", ConnectionKind.PIN)
    for code, z, lengths in (("33211", -10, [2, 16, 2]), ("30155", 0, [16])):
        (seat,) = snaps(parts, code, ConnectionKind.PIN_HOLE)
        assert xyz(seat.position) == (0, 0, z) and abs(seat.axis.z) == 1
        assert [s.length for s in seat.profile.sections] == lengths
        assert seat.profile.centered and connections_compatible(seat, pin)
    (blind,) = snaps(parts, "30285", ConnectionKind.PIN_HOLE)
    assert blind.profile.caps == "one" and not blind.profile.centered
    assert xyz(blind.position) == (0, 0, 20) and blind.axis.z == -1
    assert [s.length for s in blind.profile.sections] == [2, 16, 2]
    assert connections_compatible(blind, pin)
    short = snaps(parts, "2636", ConnectionKind.PIN_HOLE)
    assert {xyz(h.position) for h in short} == {(-5, -10, -150), (-25, -10, 150)}
    assert all([s.length for s in h.profile.sections] == [2, 6, 2] for h in short)
    assert {r.status for r in generate_selected(ldraw_dir, work, codes)} == {"covered"}


def test_shaft_uses_its_end_and_exhaust_pipes_inherit_their_pin(ldraw_dir, official_shadow, tmp_path):
    work = work_copy(official_shadow, tmp_path / "shadow")
    codes = ["40620", "14682", "65571", "s/40620s01", "u9068", "92716"]
    results = generate_selected(ldraw_dir, work, codes)
    assert [r.status for r in results] == ["covered"] * 3 + ["written"] * 3
    parts = open_parts(ldraw_dir, [pack(work)])
    (shaft,) = snaps(parts, "u9068", ConnectionKind.AXLE)
    assert xyz(shaft.position) == (-40, 0, 0) and shaft.axis.x == -1
    assert shaft.profile.caps == "one" and shaft.profile.sections[0].length == 20
    (socket,) = snaps(parts, "u9068", ConnectionKind.AXLE_HOLE)
    assert xyz(socket.position) == (40, 0, 0) and socket.axis.x == -1
    assert socket.profile.caps == "one" and connections_compatible(socket, shaft)
    pair = snaps(parts, "92716", ConnectionKind.AXLE_HOLE)
    assert sorted((h.position.z, h.axis.z) for h in pair) == [(-40, 1), (40, -1)]
    (hole,) = snaps(parts, "3700", ConnectionKind.PIN_HOLE)
    for code in codes[:3]:
        (pin,) = snaps(parts, code, ConnectionKind.PIN)
        assert xyz(pin.position) == (0, 0, 10) and pin.axis.z == -1
        assert connections_compatible(pin, hole)


def test_handheld_bars_have_the_correct_stops(ldraw_dir, official_shadow, tmp_path):
    work = work_copy(official_shadow, tmp_path / "shadow")
    codes = ["33057", "4324", "11100", "18031"]
    assert all(r.status == "written" for r in generate_selected(ldraw_dir, work, codes))
    parts = open_parts(ldraw_dir, [pack(work)])
    (clip,) = snaps(parts, "48729b", ConnectionKind.CLIP)
    (hand,) = snaps(parts, "3820", ConnectionKind.CLIP)
    for code, length, caps in (
        ("33057", 12.08, "one"),
        ("4324", 136, "one"),
        ("11100", 10, "one"),
        ("18031", 16, "two"),
    ):
        (bar,) = snaps(parts, code, ConnectionKind.BAR)
        assert bar.profile.caps == caps and bar.profile.sections[0].length == length
        assert connections_compatible(hand if code == "33057" else clip, bar)
    (leg,) = snaps(parts, "33057", ConnectionKind.BAR)
    assert xyz(leg.position) == (0, -12.08, 0) and leg.axis.y == 1


def test_skip_hollow_handles_partial_axle_teeth_and_protected_parts(ldraw_dir, official_shadow, tmp_path):
    work = work_copy(official_shadow, tmp_path / "shadow")
    (work / "parts/40620.dat").write_text("0 existing\n")
    results = generate_selected(ldraw_dir, work, ["4094a", "s/6580b", "s/40620s01", "3705", "756", "4862"])
    assert all(r.status != "written" and r.status != "error" for r in results)
    assert results[2].status == "kept"
