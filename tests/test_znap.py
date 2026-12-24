from ldraw.connection_types import METADATA_SOURCES, ConnectionRole, connections_compatible

from ldraw_shadow.generator import generate_selected
from ldraw_shadow.library import open_parts
from ldraw_shadow.shadow_file import pack, work_copy


def xyz(v):
    return v.x, v.y, v.z


def test_znap_studs_seat_in_beams_and_grids_without_replacing_holes(ldraw_dir, official_shadow, tmp_path):
    work = work_copy(official_shadow, tmp_path / "shadow")
    codes = ["32210", "32211", "32212", "32213", "32208"]
    assert all(r.status == "written" and r.rule == "znap" for r in generate_selected(ldraw_dir, work, codes))
    parts = open_parts(ldraw_dir, [pack(work)])

    def znap(code):
        return [f for f in parts.connections(code) if f.group == "znap"]

    studs = znap("32212")
    sockets = znap("32210")
    assert len(studs) == len(sockets) == 2
    stud = max(studs, key=lambda f: f.position.z)
    socket = min(sockets, key=lambda f: f.position.z)
    assert stud.role is ConnectionRole.MALE and socket.role is ConnectionRole.FEMALE
    assert xyz(stud.axis) == xyz(socket.axis) == (0, 0, 1)
    assert xyz(stud.position) == (0, 0, 21.5)
    assert xyz(socket.position) == (0, 0, -18.5)
    assert connections_compatible(stud, socket) and not connections_compatible(*studs)
    assert {xyz(f.axis) for f in znap("32211")} == {(1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1)}
    assert len(znap("32208")) == 3
    assert {xyz(f.position) for f in znap("32213")} == {(x, 0, z) for x in (-80, 0, 80) for z in (-58.5, 58.5)}
    holes = [f for f in parts.connections("32213") if f.source in METADATA_SOURCES and f.group != "znap"]
    assert len(holes) == 15
    assert not connections_compatible(stud, holes[0])
    assert {r.status for r in generate_selected(ldraw_dir, work, codes)} == {"covered"}


def test_znap_requires_a_complete_part_with_recognized_connectors(ldraw_dir, official_shadow, tmp_path):
    work = work_copy(official_shadow, tmp_path / "shadow")
    codes = ["32207", "32227", "s/32213s01", "s/32225s01", "76319"]
    assert "written" not in {r.status for r in generate_selected(ldraw_dir, work, codes)}
