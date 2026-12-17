import pytest
from ldraw.connection_metadata import parse_ldcad_text

from ldraw_shadow.rules import plate_underside, tile_underside


def official_snap_lines(shadow, code):
    path = shadow / "parts" / f"{code}.dat"
    return [line.strip() for line in path.read_text().splitlines() if line.startswith("0 !LDCAD")]


@pytest.mark.parametrize("code", ["s/26603s01", "s/69729s01", "s/87079s01", "s/90498s01"])
def test_reproduces_official_tile_underside_shadows(parts, official_shadow, code):
    assert tile_underside(parts.geometry(code)) == official_snap_lines(official_shadow, code)


@pytest.mark.parametrize(
    "code",
    [
        "s/48288s01",  # tubes only near the edges: official shadow is perimeter rows only
        "s/3001s01",  # brick: top studs and 24 LDU tall
        "22385",  # angled end: official shadow keeps 4 of the 6 cells of its bounding box
        "s/5520s01",  # rounded end: not a rectangle either
    ],
)
def test_tile_underside_declines_parts_it_does_not_fully_explain(parts, code):
    assert tile_underside(parts.geometry(code)) is None


def test_tile_4x4_without_face(parts):
    assert tile_underside(parts.geometry("s/1751s01")) == [
        "0 !LDCAD SNAP_CYL [gender=F] [caps=one] [secs=R 6 4] [pos=0 8 0] [grid=C 4 C 4 20 20]"
    ]


def positions(snap_lines):
    features = parse_ldcad_text("part", "\n".join(snap_lines)).features
    return {(f.position.x, f.position.y, f.position.z) for f in features}


@pytest.mark.parametrize("code", ["3020", "3031", "3958", "11212", "3026"])
def test_reproduces_official_plate_shadows(parts, official_shadow, code):
    assert plate_underside(parts.geometry(code)) == official_snap_lines(official_shadow, code)


def test_puts_a_receptacle_under_each_stud_of_an_l_shaped_plate(parts):
    geometry = parts.geometry("2639")  # Plate 4 x 4 Corner: 12 studs; the official receptacles match them

    assert positions(plate_underside(geometry)) == {(s.position.x, 8.0, s.position.z) for s in geometry.top_studs}


@pytest.mark.parametrize(
    "code",
    [
        "s/87079s01",  # tile: no top studs
        "s/3001s01",  # brick: 24 LDU body
        "33909",  # 2 studs over 4 tube cells: studs and tubes disagree
        "3794b",  # jumper: solid stud3 pins, not open tubes
        "60474",  # round with hole: a stud18a under the hole
    ],
)
def test_plate_underside_declines_parts_it_does_not_fully_explain(parts, code):
    assert plate_underside(parts.geometry(code)) is None
