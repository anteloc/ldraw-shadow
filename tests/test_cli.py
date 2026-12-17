from ldraw_shadow.cli import main


def run(capsys, ldraw_dir, official_shadow, work, code):
    status = main(["generate", code, "--ldraw", str(ldraw_dir), "--shadow", str(official_shadow), "--work", str(work)])
    return status, capsys.readouterr()


def test_generate_writes_the_shadow_file_into_the_working_copy(capsys, ldraw_dir, official_shadow, tmp_path):
    work = tmp_path / "offLibShadow"

    status, out = run(capsys, ldraw_dir, official_shadow, work, "s/1751s01")

    path = work / "parts" / "s" / "1751s01.dat"
    assert status == 0
    assert out.out.strip() == str(path)
    assert path.read_text().splitlines()[-1] == (
        "0 !LDCAD SNAP_CYL [gender=F] [caps=one] [secs=R 6 4] [pos=0 8 0] [grid=C 4 C 4 20 20]"
    )
    assert (work / "parts" / "3031.dat").exists()  # merged with the official library


def test_generate_refuses_to_overwrite(capsys, ldraw_dir, official_shadow, tmp_path):
    work = tmp_path / "offLibShadow"
    run(capsys, ldraw_dir, official_shadow, work, "s/1751s01")

    status, out = run(capsys, ldraw_dir, official_shadow, work, "s/1751s01")

    assert status == 1
    assert "already exists" in out.err


def test_generate_reports_parts_no_rule_explains(capsys, ldraw_dir, official_shadow, tmp_path):
    status, out = run(capsys, ldraw_dir, official_shadow, tmp_path / "offLibShadow", "3005")

    assert status == 1
    assert "no rule matched 3005" in out.err
