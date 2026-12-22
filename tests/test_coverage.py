import csv

from ldraw_shadow.coverage import model_usage, write_coverage
from ldraw_shadow.shadow_file import pack, work_copy
from ldraw_shadow.library import open_parts
from ldraw_shadow.generator import generate, generate_selected


def ref(name):
    return f"1 16 0 0 0 1 0 0 0 1 0 0 0 1 {name}\n"


def test_model_usage_expands_only_reachable_models_and_resolves_aliases(tmp_path, ldraw_dir):
    (tmp_path / "nested.mpd").write_text(
        "0 FILE main.ldr\n"
        + ref("wing.ldr") * 2
        + ref("custom.dat")
        + "0 FILE wing.ldr\n"
        + ref("41770.DAT")
        + ref("41770a.dat")
        + "0 FILE unused.ldr\n"
        + ref("3005.dat")
        + "0 FILE custom.dat\n"
        + ref("4-4edge.dat")
    )
    (tmp_path / "simple.ldr").write_text(ref("41770a.dat") + ref("not-found.dat") + ref("3024.dat") + "1 16 bad.dat\n")
    usage, issues = model_usage(tmp_path, ldraw_dir)
    assert usage == {"41770a": 2, "not-found": 1, "3024": 1}
    assert len(issues) == 1 and "simple.ldr" in issues[0]


def test_coverage_includes_parts_outside_generator_candidates(tmp_path, ldraw_dir, official_shadow):
    work = work_copy(official_shadow, tmp_path / "shadow")
    generate(open_parts(ldraw_dir, [work]), "s/1751s01", work)
    models = tmp_path / "models"
    models.mkdir()
    (models / "a.ldr").write_text("".join(ref(c + ".dat") for c in ("3024", "1751", "41770", "4092a", "missing")))
    (models / "b.ldr").write_text(ref("1751.dat"))
    write_coverage(models, ldraw_dir, pack(work), official_shadow, workers=1)
    with (tmp_path / "coverage.tsv").open() as f:
        rows = {r["code"]: r for r in csv.DictReader(f, delimiter="\t")}
    assert next(iter(rows)) == "1751"
    assert rows["1751"]["status"] == "inherited"
    assert rows["1751"]["sockets"] == "16"
    assert rows["3024"]["status"] == "existing"
    assert rows["41770a"]["status"] == "missing"
    assert rows["4092a"]["status"] == "deferred"
    assert rows["missing"]["status"] == "unresolved"


def test_existing_shadows_and_inverted_tubes_are_not_reported_as_missing(tmp_path, official_shadow, ldraw_dir):
    work = work_copy(official_shadow, tmp_path / "shadow")
    models = tmp_path / "models"
    models.mkdir()
    (models / "sample.ldr").write_text(ref("24201.dat") + ref("3586.dat") + ref("43898.dat") + ref("7826.dat"))
    write_coverage(models, ldraw_dir, pack(work), official_shadow, workers=1)
    with (tmp_path / "coverage.tsv").open() as f:
        rows = {r["code"]: r for r in csv.DictReader(f, delimiter="\t")}
    assert rows["24201"]["status"] == "studs-only"
    assert rows["3586"]["status"] == "kept"
    assert rows["43898"]["status"] == "existing"
    assert rows["7826"]["status"] == "missing"


def test_usage_ignores_drawing_primitives_and_unrelated_transform_warnings(tmp_path, ldraw_dir):
    (tmp_path / "cable.mpd").write_text(
        ref("4-4cyli.dat") + ref("s\\faxle1.dat") + "1 16 0 0 0 1 0 0 0 2 0 0 0 1 3001.dat\n"
    )
    usage, issues = model_usage(tmp_path, ldraw_dir)
    assert usage == {"3001": 1}
    assert issues == []


def test_counts_unique_stud_positions_and_compound_profiles(tmp_path, official_shadow, ldraw_dir):
    work = work_copy(official_shadow, tmp_path / "shadow")
    models = tmp_path / "models"
    models.mkdir()
    (models / "sample.ldr").write_text(ref("3024.dat") + ref("6141.dat") + ref("4495b.dat"))
    write_coverage(models, ldraw_dir, pack(work), official_shadow, workers=1)
    with (tmp_path / "coverage.tsv").open() as f:
        rows = {r["code"]: r for r in csv.DictReader(f, delimiter="\t")}
    for row in rows.values():
        assert row["studs"] == row["sockets"] == "1"


def test_duplo_sockets_and_wheel_mounts_have_distinct_coverage(tmp_path, official_shadow, ldraw_dir):
    work = work_copy(official_shadow, tmp_path / "shadow")
    models = tmp_path / "models"
    models.mkdir()
    codes = ["3437", "40666", "50944p01", "51719", "50951"]
    (models / "sample.ldr").write_text("".join(ref(c + ".dat") for c in codes))
    results = generate_selected(ldraw_dir, work, ["3437", "40666", "50944p01", "50951"])
    write_coverage(models, ldraw_dir, pack(work), official_shadow, workers=1)
    with (tmp_path / "coverage.tsv").open() as f:
        rows = {r["code"]: r for r in csv.DictReader(f, delimiter="\t")}
    for code, count in (("3437", "4"), ("40666", "8")):
        assert rows[code]["status"] == "existing"
        assert rows[code]["studs"] == rows[code]["sockets"] == count
    assert [r.status for r in results[:2]] == ["covered", "covered"]
    assert rows["50944p01"]["status"] == rows["50951"]["status"] == "generated"
    assert rows["51719"]["status"] == "inherited"
    assert rows["50951"]["studs"] == rows["50951"]["sockets"] == "0"


def test_hinges_count_as_coverage_without_adding_studs_or_sockets(tmp_path, official_shadow, ldraw_dir):
    work = work_copy(official_shadow, tmp_path / "shadow")
    generate_selected(ldraw_dir, work, ["60602", "s/30298s01"])
    models = tmp_path / "models"
    models.mkdir()
    (models / "sample.ldr").write_text(ref("60602.dat") + ref("30298.dat"))
    write_coverage(models, ldraw_dir, pack(work), official_shadow, workers=1)
    with (tmp_path / "coverage.tsv").open() as stream:
        rows = {r["code"]: r for r in csv.DictReader(stream, delimiter="\t")}
    assert rows["60602"]["status"] == "generated"
    assert rows["30298"]["status"] == "inherited"
    assert rows["60602"]["studs"] == "0"
    assert rows["30298"]["studs"] == "4"
    assert all(r["sockets"] == "0" for r in rows.values())
