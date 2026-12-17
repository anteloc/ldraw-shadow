"""End to end: generate a shadow file, then read it back through pyldraw3."""

from datetime import date

import pytest
from ldraw import ConnectionKind, ConnectionRole, ConnectionSource, connection_residual, inspect_model, load_model

from ldraw_shadow.generator import generate
from ldraw_shadow.library import open_parts
from ldraw_shadow.shadow_file import work_copy

GRID_4X4 = sorted((x, 8.0, z) for x in (-30, -10, 10, 30) for z in (-30, -10, 10, 30))


@pytest.fixture(scope="session")
def work_parts(parts, ldraw_dir, official_shadow, tmp_path_factory):
    """The library seen through a working shadow copy that holds the generated s/1751s01."""
    work = work_copy(official_shadow, tmp_path_factory.mktemp("shadow") / "offLibShadow")
    generate(parts, "s/1751s01", work, today=date(2026, 12, 17))
    return open_parts(ldraw_dir, shadows=[work])


def shadow_receptacles(features):
    return [
        f
        for f in features
        if f.kind is ConnectionKind.STUD_RECEPTACLE
        and f.role is ConnectionRole.FEMALE
        and f.source is ConnectionSource.LDCAD_SHADOW
    ]


def test_official_shadow_library_has_no_receptacles_for_tile_4x4(parts):
    assert shadow_receptacles(parts.connections("1751")) == []


def test_tile_4x4_inherits_16_receptacles_from_the_generated_subpart_shadow(work_parts):
    receptacles = shadow_receptacles(work_parts.connections("1751"))

    assert sorted((f.position.x, f.position.y, f.position.z) for f in receptacles) == GRID_4X4


@pytest.fixture
def tile_on_plate(work_parts, fixtures):
    model = load_model(fixtures / "tile-on-plate.ldr", work_parts).model
    return inspect_model(model, work_parts)


def test_each_plate_stud_meets_a_tile_receptacle(tile_on_plate):
    plate, tile = tile_on_plate.occurrences
    studs = [f for f in plate.connections if f.kind is ConnectionKind.STUD]
    receptacles = shadow_receptacles(tile.connections)

    assert len(studs) == len(receptacles) == 16
    for stud in studs:
        nearest = min(receptacles, key=lambda r: abs(r.position - stud.position))
        assert connection_residual(stud, nearest).distance == pytest.approx(0)
