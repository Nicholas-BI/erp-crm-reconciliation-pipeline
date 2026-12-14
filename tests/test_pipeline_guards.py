"""The run must stop, and export nothing, when an integrity check fails."""
import filecmp
import shutil

from generate import generate_data
from pipeline import run


def test_generator_is_deterministic(built, tmp_path):
    generate_data.main(tmp_path / "data")
    a, b = built / "data" / "raw", tmp_path / "data" / "raw"
    files = [p.relative_to(a).as_posix() for p in a.rglob("*.csv")]
    match, mismatch, errors = filecmp.cmpfiles(a, b, files, shallow=False)
    assert not mismatch and not errors


def test_duplicate_invoice_line_stops_the_run(built, tmp_path):
    raw = tmp_path / "raw"
    shutil.copytree(built / "data" / "raw", raw)
    inv = raw / "erp_invoice_lines.csv"
    lines = inv.read_text().splitlines(keepends=True)
    inv.write_text("".join(lines + [lines[1]]))      # repeat one invoice line

    out = tmp_path / "out"
    code = run.main(["--raw", str(raw), "--db", str(tmp_path / "wh.duckdb"), "--out", str(out)])
    assert code == 1
    assert not (out / "marts").exists()
