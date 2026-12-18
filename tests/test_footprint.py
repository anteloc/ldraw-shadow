import math

from ldraw_shadow.footprint import Faces


def stud_circle(x, z, radius=6):
    """The centre and eight points around a stud of ``radius`` at (x, z)."""
    angles = [i * math.pi / 4 for i in range(8)]
    return [(x, z)] + [(x + radius * math.cos(a), z + radius * math.sin(a)) for a in angles]


def test_a_plate_covers_its_rectangle_and_nothing_beyond(parts):
    footprint = Faces(parts).footprint("3020")  # Plate 2 x 4: x -40..40, z -20..20

    assert footprint.covers([(0, 0), (35, 15), (-39, -19)]).all()
    assert not footprint.covers([(45, 0), (0, 25)]).any()


def test_the_angled_end_cuts_the_cells_the_official_shadow_leaves_out(parts):
    footprint = Faces(parts).footprint("22385")  # Tile 3 x 2 with Angled End; official keeps z = 0 and 20

    assert all(footprint.covers(stud_circle(x, z)).all() for x in (-10, 10) for z in (0, 20))
    assert not any(footprint.covers(stud_circle(x, -20)).all() for x in (-10, 10))


def test_the_cavity_ceiling_is_narrower_than_the_outline_at_a_curved_edge(parts):
    faces = Faces(parts)  # Plate 4 x 8 Curved Right: the official shadow leaves out the cell at (70, -10)

    assert faces.footprint("713a").covers(stud_circle(70, -10, radius=8)).all()
    assert not faces.footprint("713a", y=4).covers(stud_circle(70, -10, radius=5.9)).all()


def test_clearance_follows_the_sloped_roof_and_rejects_open_holes(parts):
    faces = Faces(parts)
    assert math.isclose(faces.clearance("54200", 0, [(0, 0)]), 7)
    assert math.isclose(faces.clearance("54200", 0, [(0, 0), (0, -5.9)]), 4)
    assert faces.clearance("s/72046s01", 8, [(0, 0), (5, 0)]) is None


def test_bore_needs_a_full_wall_and_follows_adjoining_sections(parts):
    faces = Faces(parts)
    assert faces.bore_length("7610", 3, 4) == 7
    triangles = faces.triangles("7610")
    faces.cache["partial"] = triangles[triangles[:, :, 0].min(axis=1) >= 0]
    assert faces.bore_length("partial", 3, 4) == 0
