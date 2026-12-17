import pytest
from ldraw.connection_metadata import parse_ldcad_text
from ldraw.connection_types import METADATA_SOURCES

from ldraw_shadow.footprint import Faces
from ldraw_shadow.generator import receptacle_positions
from ldraw_shadow.rules import narrow_underside, wide_underside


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
        "s/3001s01",  # brick 2 x 4: R 6 20 at y = 24
        "30072",  # brick 12 x 24: open tubes with 4 fillets (stud4f4n)
    ],
)
def test_reproduces_official_grid_shadows(parts, faces, official_shadow, code):
    assert wide_underside(parts.geometry(code), faces) == official_snap_lines(official_shadow, code)


@pytest.mark.parametrize(
    "code",
    [
        "2639",  # Plate 4 x 4 Corner: L-shaped
        "22385",  # Tile 3 x 2 with Angled End: the angle cuts 2 of the 6 cells
        "s/48288s01",  # Tile 8 x 16: tubes only near the edges, so receptacles only there
        "33909",  # Plate 2 x 2 with 2 Studs on One Edge: receptacles under studless cells too
        "2356",  # Brick 4 x 6: open tubes with 4 fillets (stud4f4s)
    ],
)
def test_matches_official_receptacles_of_irregular_parts(parts, faces, code):
    assert proposed(wide_underside(parts.geometry(code), faces)) == official_receptacles(parts, code)


def test_tile_4x4_without_face(parts, faces):
    assert wide_underside(parts.geometry("s/1751s01"), faces) == [
        "0 !LDCAD SNAP_CYL [gender=F] [caps=one] [secs=R 6 4] [pos=0 8 0] [grid=C 4 C 4 20 20]"
    ]


@pytest.mark.parametrize(
    "code",
    [
        "4595",  # brick 1 x 2 x 0.667: a 2/3 brick body
        "6213",  # brick 2 x 6 x 3: taller parts are left out for now
        "3794b",  # jumper: solid stud3 pins, not open tubes
        "60474",  # round with hole: a stud18a under the hole
        "u9033",  # tubes turned off the stud grid
        "6141",  # Plate 1 x 1 Round: no cell around its tube fits inside
        "30094",  # open tubes without base edges (stud4a): left out, they mostly sit inside slopes
    ],
)
def test_declines_parts_it_does_not_explain(parts, faces, code):
    assert wide_underside(parts.geometry(code), faces) is None


@pytest.mark.parametrize(
    "code",
    [
        *("3623", "3710", "3666", "3460", "s/6636s01"),  # 1 x 3, 4, 6, 8 plates, 1 x 6 tile
        *("s/3004s01", "s/3622s01", "s/3009s01", "s/3008s01"),  # 1 x 2, 3, 6, 8 bricks: S 6 20 at y = 24
    ],
)
def test_narrow_underside_reproduces_official_one_wide_shadows(parts, faces, official_shadow, code):
    assert narrow_underside(parts.geometry(code), faces) == official_snap_lines(official_shadow, code)


def test_narrow_underside_covers_a_printed_variant_like_its_base_part(parts, faces, official_shadow):
    assert narrow_underside(parts.geometry("3710py0"), faces) == official_snap_lines(official_shadow, "3710")


@pytest.mark.parametrize(
    "code",
    [
        "3020",  # 2 wide: open tubes, for wide_underside
        "3024",  # plate 1 x 1: no pins
    ],
)
def test_narrow_underside_declines_parts_it_does_not_explain(parts, faces, code):
    assert narrow_underside(parts.geometry(code), faces) is None
