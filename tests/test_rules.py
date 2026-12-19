import pytest
from ldraw.connection_metadata import parse_ldcad_text
from ldraw.connection_types import METADATA_SOURCES

from ldraw_shadow.footprint import Faces
from ldraw_shadow.generator import receptacle_positions
from ldraw_shadow.rules import (
    capped_tubes,
    head_socket,
    hinge_socket,
    isolated_tube,
    narrow_underside,
    partial_grid,
    single_underside,
    supported_grid,
    wide_underside,
)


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
        "6213",  # brick 2 x 6 x 3: a complete 68 LDU deep grid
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


def test_recognizes_openings_in_stepped_official_cylinders(parts):
    assert official_receptacles(parts, "35480") == {(-10, 8, 0), (10, 8, 0)}
    assert official_receptacles(parts, "43898") == {(0, 8, 0)}
    assert official_receptacles(parts, "85861") == {(0, 8, 0)}
    assert not proposed(["0 !LDCAD SNAP_CYL [gender=F] [secs=R 8 2 R 6 16 R 8 2] [center=true]"])


@pytest.mark.parametrize("code,count", [("s/85984s01", 2), ("s/7825s02", 3), ("s/7835s02", 4)])
def test_cheese_slopes_use_round_sockets_at_the_origin(parts, faces, code, count):
    assert narrow_underside(parts.geometry(code), faces) == [
        f"0 !LDCAD SNAP_CYL [gender=F] [caps=one] [secs=R 6 4] [grid=C {count} 1 20 0]"
    ]


@pytest.mark.parametrize("code", ["54200", "7826", "7827"])
def test_single_cheese_slopes_match_rolands_socket(parts, faces, official_shadow, code):
    assert single_underside(parts.geometry(code), faces) == official_snap_lines(official_shadow, "s/54200s01")


@pytest.mark.parametrize(
    "code,shape,depth,y",
    [
        ("s/3024s01", "S", 4, 8),
        ("s/3005s01", "S", 20, 24),
        ("49307", "S", 6, 0),
        ("35464", "S", 5, 0),
        ("7818", "R", 6, 8),
        ("s/7126s01", "S", 6, 24),
        ("72046", "R", 4, 8),
        ("72078", "S", 4, 8),
    ],
)
def test_single_underside_measures_the_opening_and_clear_depth(parts, faces, code, shape, depth, y):
    lines = single_underside(parts.geometry(code), faces)
    assert proposed(lines) == {(0, y, 0)}
    assert f"[secs={shape} 6 {depth}]" in lines[0]


@pytest.mark.parametrize("code", ["s/7825s03", "s/72046s01", "20482", "3023b", "7610", "98138", "15470"])
def test_single_underside_declines_partial_or_open_geometry_and_larger_parts(parts, faces, code):
    assert single_underside(parts.geometry(code), faces) is None


@pytest.mark.parametrize("code", ["s/41770as01", "s/41770bs01"])
def test_wing_partial_tubes_complete_the_row(parts, faces, code):
    assert proposed(wide_underside(parts.geometry(code), faces)) == {(-10, 8, z) for z in (-30, -10, 10, 30)}


@pytest.mark.parametrize("code", ["44666", "s/73110s01", "s/42609s01"])
def test_plate_tubes_end_at_the_plate_not_the_attachment(parts, faces, code):
    lines = wide_underside(parts.geometry(code), faces)
    assert {y for _, y, _ in proposed(lines)} == {8}
    assert all("[secs=R 6 4]" in line for line in lines)


def test_two_socket_heights_on_one_trailer(parts, faces):
    cells = proposed(wide_underside(parts.geometry("968"), faces))
    assert {(-30, 8, -130), (-30, 24, 130)} <= cells
    assert {y for _, y, z in cells if z <= 10} == {8}
    assert {y for _, y, z in cells if z >= 50} == {24}


@pytest.mark.parametrize(
    "code,expected",
    [
        ("2428", {(x, 14, 0) for x in range(-190, 191, 20)}),
        ("79987", {(x, 8, 0) for x in (-20, 0, 20)}),
        ("15540", {(0, 8, z) for z in range(-30, 51, 20)}),
        ("77844", {(0, 8, 0), (0, 8, 20), (0, 8, 40), (20, 8, 0), (40, 8, 0)}),
    ],
)
def test_one_wide_rows_and_corners(parts, faces, code, expected):
    assert proposed(narrow_underside(parts.geometry(code), faces)) == expected


@pytest.mark.parametrize("code", ["4218a", "4219a"])
def test_sideways_pins_are_not_rows(parts, faces, code):
    assert narrow_underside(parts.geometry(code), faces) is None


def test_tall_parts_with_a_local_bottom_cavity(parts, faces):
    lines = wide_underside(parts.geometry("2042"), faces)
    assert proposed(lines) == {(x, 168, z) for x in range(-50, 51, 20) for z in (-10, 10)}
    assert "[secs=R 6 4]" in lines[0]
    assert proposed(wide_underside(parts.geometry("4222a"), faces)) == {
        (x, 24, z) for x in (-10, 10) for z in (-10, 10)
    }


def test_mixed_open_tubes_on_a_flat_wedge(parts, faces):
    cells = proposed(wide_underside(parts.geometry("62743"), faces))
    assert {(-10, 8, 10), (10, 8, 10)} <= cells
    assert (0, 8, 0) not in cells  # axle hole


@pytest.mark.parametrize("code", ["4445", "3738", "32001", "87609"])
def test_complete_stud4a_grids_match_official_positions(parts, faces, code):
    assert proposed(wide_underside(parts.geometry(code), faces)) == official_receptacles(parts, code)


def test_tapered_wedge_uses_only_the_supported_base_grid(parts, faces):
    assert proposed(wide_underside(parts.geometry("s/93591s01"), faces)) == {
        (x, 32, z) for x in (-30, -10, 10, 30) for z in (-20, 0, 20, 40)
    }


def test_partial_tubes_follow_mirrors_and_quarter_turns(parts, faces):
    assert proposed(wide_underside(parts.geometry("41769"), faces)) == {(10, 8, z) for z in (-30, -10, 10, 30)}
    cells = proposed(wide_underside(parts.geometry("73110"), faces))
    assert len(cells) == 24
    assert {(-50, 8, -50), (-50, 8, 50), (50, 8, -50), (50, 8, 50)} <= cells


@pytest.mark.parametrize(
    "code,y,sections",
    [
        ("4223", 48, "R 6 36 R 4 12"),
        ("24947", 32, "R 6 4 R 4 4"),
        ("7610", 8, "R 6 5 R 4 7"),
        ("80337", 8, "R 6 5 R 4 7"),
    ],
)
def test_isolated_tubes_stop_at_the_shoulder(parts, faces, code, y, sections):
    lines = isolated_tube(parts.geometry(code), faces)
    assert f"0 !LDCAD SNAP_CYL [gender=F] [caps=none] [secs={sections}] [pos=0 {y} 0]" in lines
    expected = {(0, y, 0)}
    if code == "4223":
        expected.update((x, y, z) for x in (-10, 10) for z in (-10, 10))
    assert proposed(lines) == expected


@pytest.mark.parametrize("code", ["3778", "2435", "14769p82"])
def test_round_bases_use_the_authored_grid_around_the_tube(parts, faces, code):
    assert proposed(isolated_tube(parts.geometry(code), faces)) == official_receptacles(parts, code)


@pytest.mark.parametrize("code,y", [("u9119", 0), ("80677", 8)])
def test_round_base_with_solid_cap_has_only_four_sockets(parts, faces, code, y):
    assert proposed(isolated_tube(parts.geometry(code), faces)) == {(x, y, z) for x in (-10, 10) for z in (-10, 10)}


def test_isolated_closed_tube_matches_original_round_plate(parts, faces, official_shadow):
    lines = isolated_tube(parts.geometry("6141"), faces)
    assert lines and lines[0] in official_snap_lines(official_shadow, "6141")


@pytest.mark.parametrize("code", ["3022", "3003", "32008", "3680", "18742", "66961"])
def test_isolated_tubes_exclude_grid_supports_recesses_and_short_bores(parts, faces, code):
    assert isolated_tube(parts.geometry(code), faces) is None


@pytest.mark.parametrize("code,end_z", [("4784", 120), ("4876", 360)])
def test_two_independent_rows_at_opposite_ends(parts, faces, code, end_z):
    sockets = proposed(narrow_underside(parts.geometry(code), faces))
    assert sockets == {(x, y, z) for x in (-30, -10, 10, 30) for y, z in [(0, 0), (-176, end_z)]}


def test_parallel_and_perpendicular_staircase_rows(parts, faces):
    sockets = proposed(narrow_underside(parts.geometry("2046"), faces))
    assert sockets == {(x, 0, z) for x in (0, -20) for z in (-30, -10, 10, 30)} | {
        (x, -176, 70) for x in (-100, -80, -60, -40)
    }


@pytest.mark.parametrize("code", ["27976", "28387", "28466"])
def test_rows_under_curved_surfaces_use_local_heights(parts, faces, code):
    cells = proposed(narrow_underside(parts.geometry(code), faces))
    assert len(cells) == 8
    assert len({y for x, y, z in cells}) == 2


def test_a_mixed_height_part_without_distinct_mouths_is_rejected(parts, faces):
    assert narrow_underside(parts.geometry("80567"), faces) is None


def test_row_depth_clears_the_outer_edge_of_the_stud(parts, faces):
    lines = narrow_underside(parts.geometry("5842"), faces)
    assert len(lines) == 2
    assert all("[secs=S 6 4]" in line for line in lines)


@pytest.mark.parametrize("code", ["s/92262s02", "92262", "92263", "92262py0", "92263py0"])
def test_hollow_door_matches_the_authored_hinge_on_the_printed_door(parts, faces, code):
    lines = hinge_socket(parts.geometry(code), faces)
    assert lines == ["0 !LDCAD SNAP_CYL [gender=F] [caps=one] [secs=R 6 4] [pos=0 48 0]"]
    assert proposed(lines) == official_receptacles(parts, "92262ph1")


@pytest.mark.parametrize("code", ["3188", "s/777s02", "s/58381s04"])
def test_hinge_needs_a_shallow_round_socket_on_a_door(parts, faces, code):
    assert hinge_socket(parts.geometry(code), faces) is None


def test_parallel_deep_pin_rows_leave_the_center_open(parts, faces):
    lines = narrow_underside(parts.geometry("30516"), faces)
    assert len(lines) == 2
    assert proposed(lines) == {(x, 32, z) for x in (-30, 30) for z in (-30, -10, 10, 30)}
    assert all("[secs=S 6 28]" in line for line in lines)


def test_fractional_pin_depth_is_preserved(parts, faces):
    lines = narrow_underside(parts.geometry("17454"), faces)
    assert lines == ["0 !LDCAD SNAP_CYL [gender=F] [caps=one] [secs=S 6 5.25] [pos=0 48 0] [grid=C 4 1 20 0]"]


def test_measured_tube_grid_stops_at_the_walls_of_the_bed(parts, faces):
    lines = wide_underside(parts.geometry("4336"), faces)
    assert proposed(lines) == {(x, 0, z) for x in (-10, 10) for z in range(-50, 51, 20)}
    assert all("[secs=R 6 16]" in line for line in lines)


@pytest.mark.parametrize("code", ["39767", "30338", "16685"])
def test_nonstandard_tubes_require_a_complete_supported_grid(parts, faces, code):
    assert wide_underside(parts.geometry(code), faces) is None


def test_measured_pins_reject_partial_rows(parts, faces):
    assert narrow_underside(parts.geometry("s/60644s01"), faces) is None


@pytest.mark.parametrize(
    "code,expected",
    [
        ("s/2906s01", {(40, 8, 0), (60, 8, 0)}),
        ("30022", {(-10, 69.28, 0), (10, 69.28, 0)}),
        ("s/66956s01", {(-10, -8, 10), (10, -8, 10)}),
    ],
)
def test_pin_pair_uses_its_own_opening_plane(parts, faces, code, expected):
    lines = narrow_underside(parts.geometry(code), faces)
    assert proposed(lines) == expected
    assert len(lines) == 1 and "[secs=S 6 4]" in lines[0]


@pytest.mark.parametrize("code", ["947a", "3488"])
def test_raised_pin_needs_walls_on_both_sides(parts, faces, code):
    assert narrow_underside(parts.geometry(code), faces) is None


@pytest.mark.parametrize("code", ["3062a", "23714", "13459", "30322"])
def test_capped_tubes_match_official_sockets(parts, faces, code):
    assert proposed(capped_tubes(parts.geometry(code), faces)) == official_receptacles(parts, code)


@pytest.mark.parametrize("code", ["30213", "11127", "s/777s02"])
def test_bore_continues_above_the_tube_primitive(parts, faces, code):
    assert capped_tubes(parts.geometry(code), faces) == [
        "0 !LDCAD SNAP_CYL [gender=F] [caps=one] [secs=R 6 20] [pos=0 24 0]"
    ]


def test_adjacent_tubes_measure_each_bore_from_its_own_rim(parts, faces):
    lines = capped_tubes(parts.geometry("10884"), faces)
    assert proposed(lines) == {(0, 16, 10), (0, 15.998, -10)}
    assert {line.split("[secs=")[1].split("]")[0] for line in lines} == {"R 6 11.87", "R 6 11.868"}


@pytest.mark.parametrize("code", ["35574", "30094", "74169", "4610", "s/4728s02", "13792"])
def test_capped_tubes_require_free_rims_and_closed_bores(parts, faces, code):
    assert capped_tubes(parts.geometry(code), faces) is None


@pytest.mark.parametrize("code", ["s/3038s01", "s/3039s01", "s/3041s01"])
def test_grid_under_a_sloped_roof_matches_official_sockets(parts, faces, code):
    assert proposed(supported_grid(parts.geometry(code), faces)) == official_receptacles(parts, code)


def test_grid_uses_clearance_to_the_lowest_obstruction(parts, faces):
    assert supported_grid(parts.geometry("4610"), faces) == [
        "0 !LDCAD SNAP_CYL [gender=F] [caps=one] [secs=R 6 5] [pos=0 0 0] [grid=C 2 C 3 20 20]"
    ]


@pytest.mark.parametrize("code", ["30213", "35574", "10884", "39767", "2598ps1", "2418a"])
def test_tubes_and_open_rims_do_not_imply_a_grid(parts, faces, code):
    assert supported_grid(parts.geometry(code), faces) is None


@pytest.mark.parametrize("code", ["2446", "11255", "3624", "4485", "51283"])
def test_head_socket_matches_authored_position(parts, faces, code):
    assert proposed(head_socket(parts.geometry(code), faces)) == official_receptacles(parts, code)


@pytest.mark.parametrize("code", ["13792", "s/30124bs01", "30171b", "4485b", "30561", "3201", "20904"])
def test_headwear_takes_a_stud_inside_the_shell(parts, faces, code):
    assert head_socket(parts.geometry(code), faces) == [
        "0 !LDCAD SNAP_CYL [gender=F] [caps=one] [secs=R 6 4] [pos=0 0 0]"
    ]


def test_beehive_uses_the_minifigure_head_seat_in_the_part_instructions(parts, faces):
    assert proposed(head_socket(parts.geometry("35574"), faces)) == {(0, 16, 0)}


@pytest.mark.parametrize("code", ["s/20904s01", "20904ps0", "s/4485bs01", "24067", "92198", "25977", "3901"])
def test_head_socket_rejects_mirrored_halves_duplicate_tubes_and_unverified_bores(parts, faces, code):
    assert head_socket(parts.geometry(code), faces) is None


def test_cockpit_only_includes_sockets_with_support_around_the_stud(parts, faces):
    lines = partial_grid(parts.geometry("47406"), faces)
    assert proposed(lines) == {(x, 0, z) for x in (-30, -10, 10, 30) for z in (10, 30)} | {(-10, 0, -10), (10, 0, -10)}
    assert all("[secs=R 6 5.25]" in line for line in lines)


def test_sound_brick_omits_obstructed_positions(parts, faces):
    lines = partial_grid(parts.geometry("3677"), faces)
    assert proposed(lines) == {(x, 0, z) for x in (-30, -10, 10, 30) for z in (-10, 10, 30)} - {(30, 0, 10)}
    assert all("[secs=R 6 5]" in line for line in lines)


@pytest.mark.parametrize("code", ["s/47406s01", "39767", "2418a", "2598ps2", "2426c01", "2582"])
def test_partial_grid_rejects_single_rows_unsupported_rims_and_sliding_slots(parts, faces, code):
    assert partial_grid(parts.geometry(code), faces) is None
