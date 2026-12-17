import pytest

from ldraw_shadow.rules import tile_underside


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
def test_declines_parts_it_does_not_fully_explain(parts, code):
    assert tile_underside(parts.geometry(code)) is None


def test_tile_4x4_without_face(parts):
    assert tile_underside(parts.geometry("s/1751s01")) == [
        "0 !LDCAD SNAP_CYL [gender=F] [caps=one] [secs=R 6 4] [pos=0 8 0] [grid=C 4 C 4 20 20]"
    ]
