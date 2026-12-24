import csv
from zipfile import ZipFile

from ldraw_shadow.cli import main
from ldraw_shadow.coverage import write_coverage
from ldraw_shadow.generator import generate_selected
from ldraw_shadow.shadow_file import pack, work_copy


def rows(path):
    with path.open() as stream:
        return {r["code"]: r for r in csv.DictReader(stream, delimiter="\t")}


def ref(code):
    return f"1 16 0 0 0 1 0 0 0 1 0 0 0 1 {code}.dat\n"


def test_inventory_distinguishes_files_from_resolved_snaps_and_ranks_parts(tmp_path, capsys):
    ldraw = tmp_path / "ldraw"
    (ldraw / "parts/s").mkdir(parents=True)
    (ldraw / "p").mkdir()
    (ldraw / "LDConfig.ldr").touch()
    for code, name, kind, child in (
        ("s/1s01", "~Base", "Subpart", ""),
        ("1", "Brick", "Part", "s/1s01"),
        ("2", "Plate", "Part", ""),
        ("3", "Tile", "Part", ""),
        ("4", "Sticker 1", "Part", ""),
        ("5", "Assembly", "Shortcut", "1"),
        ("6", "~Moved to 3", "Part", "3"),
        ("7", "=Other", "Part Alias", "2"),
        ("8", "Glass", "Part", ""),
        ("9", "Sign", "Part", ""),
    ):
        (ldraw / "parts" / f"{code}.dat").write_text(
            f"0 {name}\n0 !LDRAW_ORG {kind} UPDATE 2026-03\n" + (ref(child) if child else "3 16 0 0 0 1 0 0 1 1 0\n")
        )
    work = tmp_path / "work/shadow"
    (work / "parts/s").mkdir(parents=True)
    (work / "parts/s/1s01.dat").write_text("0 !LDCAD SNAP_CYL [gender=M] [secs=R 4 15]\n")
    (work / "parts/2.dat").write_text("0 // only a hint\n")
    (work / "parts/7.dat").write_text("0 // protects 2\n")
    (work / "parts/5.dat").write_text("0 !LDCAD SNAP_INCL [ref=8.dat]\n")
    csl = pack(work)
    models = tmp_path / "models"
    models.mkdir()
    (models / "x.ldr").write_text(ref("3") * 2 + ref("4") + ref("8") + ref("9"))
    (models / "y.ldr").write_text(ref("6"))
    assert main(["coverage", "--ldraw", str(ldraw), "--work", str(work), "--models", str(models)]) == 0
    output = capsys.readouterr().out
    assert "2/6" in output and "33.33%" in output
    assert "1/6" in output and "16.67%" in output
    parts = rows(work.parent / "part-shadow-coverage.tsv")
    assert set(parts) == set("123456789")
    assert parts["1"]["own_shadow_file"] == "no" and parts["1"]["has_shadow_snaps"] == "yes"
    assert parts["2"]["own_shadow_file"] == "yes" and parts["2"]["has_shadow_snaps"] == "no"
    assert parts["5"]["category"] == "Shortcut" and parts["6"]["category"] == "Moved"
    gaps = rows(work.parent / "remaining-parts.tsv")
    assert list(gaps) == ["3", "9", "8", "4"]
    assert gaps["3"]["models"] == "2" and gaps["3"]["occurrences"] == "3"
    assert gaps["8"]["protected"] == "yes"
    with ZipFile(csl) as archive:
        assert len(archive.namelist()) == 4

    (work.parent / "missing.tsv").write_text("3\tTile\n")
    assert main(["coverage", "--ldraw", str(ldraw), "--work", str(work)]) == 0
    gaps = rows(work.parent / "remaining-parts.tsv")
    assert gaps["3"]["models"] == gaps["3"]["occurrences"] == ""
    assert gaps["3"]["review_group"] == "2. Usage not measured"
    assert gaps["3"]["generator_missing"] == "yes"
    assert gaps["9"]["generator_missing"] == "no"


def test_model_coverage_counts_bars_and_inherited_pins(tmp_path, ldraw_dir, official_shadow):
    work = work_copy(official_shadow, tmp_path / "shadow")
    generate_selected(ldraw_dir, work, ["33057", "s/40620s01"])
    models = tmp_path / "models"
    models.mkdir()
    (models / "a.ldr").write_text(ref("33057") + ref("40620"))
    write_coverage(models, ldraw_dir, pack(work), official_shadow, workers=1)
    parts = rows(tmp_path / "coverage.tsv")
    assert parts["33057"]["status"] == "generated"
    assert parts["40620"]["status"] == "inherited"
    assert all(r["studs"] == r["sockets"] == "0" for r in parts.values())
