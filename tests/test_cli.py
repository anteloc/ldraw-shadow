import zipfile

from ldraw_shadow.cli import main


def run(capsys, ldraw_dir, official_shadow, work, *args):
    status = main(["generate", *args, "--ldraw", str(ldraw_dir), "--shadow", str(official_shadow), "--work", str(work)])
    return status, capsys.readouterr().out


def test_generate_writes_the_shadow_file_into_the_working_copy(capsys, ldraw_dir, official_shadow, tmp_path):
    work = tmp_path / "offLibShadow"

    status, out = run(capsys, ldraw_dir, official_shadow, work, "s/1751s01")

    path = work / "parts" / "s" / "1751s01.dat"
    assert status == 0
    assert out == f"written: s/1751s01 -> {path}\n"
    assert path.read_text().splitlines()[-1] == (
        "0 !LDCAD SNAP_CYL [gender=F] [caps=one] [secs=R 6 4] [pos=0 8 0] [grid=C 4 C 4 20 20]"
    )
    assert (work / "parts" / "3031.dat").exists()  # merged with the official library
    with zipfile.ZipFile(tmp_path / "offLibShadow.csl") as csl:  # packed for LDCad
        assert csl.read("parts/s/1751s01.dat") == path.read_bytes()


def test_rerun_confirms_the_file_and_leaves_it_alone(capsys, ldraw_dir, official_shadow, tmp_path):
    work = tmp_path / "offLibShadow"
    run(capsys, ldraw_dir, official_shadow, work, "s/1751s01")
    before = (work / "parts" / "s" / "1751s01.dat").read_bytes()

    status, out = run(capsys, ldraw_dir, official_shadow, work, "s/1751s01")

    assert status == 0
    assert out == "covered: s/1751s01 (agrees)\n"
    assert (work / "parts" / "s" / "1751s01.dat").read_bytes() == before


def test_generate_fails_for_parts_still_missing_receptacles(capsys, ldraw_dir, official_shadow, tmp_path):
    status, out = run(capsys, ldraw_dir, official_shadow, tmp_path / "offLibShadow", "s/1751s01", "32008")

    assert status == 1
    assert out.splitlines()[-1] == "missing: 32008"


def test_explicit_codes_respect_parents_and_generation_order(capsys, ldraw_dir, official_shadow, tmp_path):
    work = tmp_path / "offLibShadow"
    status, out = run(capsys, ldraw_dir, official_shadow, work, "1751", "s/1751s01", "s/88646s01")
    assert status == 1
    assert "kept: s/88646s01" in out
    assert not (work / "parts/s/88646s01.dat").exists()
    assert not (work / "parts/1751.dat").exists()
    assert (work / "parts/s/1751s01.dat").exists()


def test_refuse_output_inside_the_official_library(capsys, ldraw_dir, tmp_path):
    import pytest

    official = tmp_path / "official"
    official.mkdir()
    with pytest.raises(SystemExit):
        run(capsys, ldraw_dir, official, official, "s/1751s01")
    assert list(official.iterdir()) == []


def test_explicit_parent_after_an_earlier_generated_subpart(capsys, ldraw_dir, official_shadow, tmp_path):
    work = tmp_path / "shadow"
    run(capsys, ldraw_dir, official_shadow, work, "s/8008s01")
    status, out = run(capsys, ldraw_dir, official_shadow, work, "8008")
    assert status == 0
    assert "written: 8008" in out
    assert (work / "parts/8008.dat").read_text().count("SNAP_CYL") == 1
