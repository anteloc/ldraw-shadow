import pytest
from ldraw.connection_metadata import parse_ldcad_text
from ldraw.connection_types import METADATA_SOURCES

from ldraw_shadow.footprint import Faces
from ldraw_shadow.generator import receptacle_positions
from ldraw_shadow.rules import plate_underside


@pytest.fixture(scope="module")
def faces(parts):
    return Faces(parts)


def official_snap_lines(shadow, code):
    path = shadow / "parts" / f"{code}.dat"
    return [line.strip() for line in path.read_text().splitlines() if line.startswith("0 !LDCAD")]


def official_receptacles(parts, code):
    return receptacle_positions(f for f in parts.geometry(code).connections if f.source in METADATA_SOURCES)


def proposed(snap_lines):
    return receptacle_positions(parse_ldcad_text("part", "\n".join(snap_lines)).features)


@pytest.mark.parametrize(
    "code",
    [
        *("s/26603s01", "s/69729s01", "s/87079s01", "s/90498s01"),  # tiles
        *("3020", "3031", "3958", "11212", "3026"),  # plates
    ],
)
def test_reproduces_official_grid_shadows(parts, faces, official_shadow, code):
    assert plate_underside(parts.geometry(code), faces) == official_snap_lines(official_shadow, code)


@pytest.mark.parametrize(
    "code",
    [
        "2639",  # Plate 4 x 4 Corner: L-shaped
        "22385",  # Tile 3 x 2 with Angled End: the angle cuts 2 of the 6 cells
        "s/48288s01",  # Tile 8 x 16: tubes only near the edges, so receptacles only there
        "33909",  # Plate 2 x 2 with 2 Studs on One Edge: receptacles under studless cells too
    ],
)
def test_matches_official_receptacles_of_irregular_parts(parts, faces, code):
    assert proposed(plate_underside(parts.geometry(code), faces)) == official_receptacles(parts, code)


def test_leaves_out_cells_a_curve_narrows_even_where_the_official_shadow_keeps_one(parts, faces):
    # Plate 4 x 8 Curved Right: the curve narrows the cavity at (70, -10) and (30, 30) alike, yet the
    # official shadow keeps only (30, 30). The rule leaves both out: incomplete, never wrong.
    found = proposed(plate_underside(parts.geometry("713a"), faces))

    assert found < official_receptacles(parts, "713a")
    assert (70.0, 8.0, -10.0) not in found


def test_tile_4x4_without_face(parts, faces):
    assert plate_underside(parts.geometry("s/1751s01"), faces) == [
        "0 !LDCAD SNAP_CYL [gender=F] [caps=one] [secs=R 6 4] [pos=0 8 0] [grid=C 4 C 4 20 20]"
    ]


@pytest.mark.parametrize(
    "code",
    [
        "s/3001s01",  # brick: 24 LDU body
        "3794b",  # jumper: solid stud3 pins, not open tubes
        "60474",  # round with hole: a stud18a under the hole
        "u9033",  # tubes turned off the stud grid
        "6141",  # Plate 1 x 1 Round: no cell around its tube fits inside
    ],
)
def test_declines_parts_it_does_not_explain(parts, faces, code):
    assert plate_underside(parts.geometry(code), faces) is None
