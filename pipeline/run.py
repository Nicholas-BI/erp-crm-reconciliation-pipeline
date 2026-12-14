"""Run the Ridgeline ERP + CRM pipeline end to end.

    python -m pipeline.run                 # build data/warehouse.duckdb and output/
    python -m pipeline.run --raw other/raw # point at another extract folder

Layers run in order, each a folder of plain SQL files:

    staging  -> load each raw CSV as text, rename columns, nothing else
    clean    -> types, dates, dedupe, state codes, name keys, snapshot recovery
    match    -> link CRM companies to ERP customers and won deals to orders
    marts    -> the tables people use: sales, reconciliation, commission, deals
    checks   -> data quality rules; each returns the rows that break it

A check marked `error` protects the pipeline itself (keys, tie-outs, parsing). If any
error check returns rows, the run stops before exporting anything. `warn` and `info`
checks are problems in the source systems: they are reported, not fatal.
"""
from __future__ import annotations

import argparse
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
SQL = ROOT / "sql"
LAYERS = ["staging", "clean", "match", "marts"]
MARTS = ["mart_sales_monthly", "mart_customer_reconciliation", "mart_commission_monthly",
         "mart_deal_reconciliation"]


@dataclass
class Check:
    name: str
    severity: str
    description: str
    sql: str

    @classmethod
    def from_file(cls, path: Path) -> "Check":
        text = path.read_text()
        meta = dict(re.findall(r"^--\s*(name|severity|description):\s*(.+)$", text, re.M))
        missing = {"name", "severity", "description"} - meta.keys()
        if missing:
            raise ValueError(f"{path.name}: header is missing {sorted(missing)}")
        if meta["severity"] not in {"error", "warn", "info"}:
            raise ValueError(f"{path.name}: severity must be error, warn or info")
        return cls(meta["name"].strip(), meta["severity"].strip(), meta["description"].strip(), text)


def render(sql: str, params: dict[str, str]) -> str:
    for key, value in params.items():
        sql = sql.replace("{{" + key + "}}", value)
    leftover = re.findall(r"\{\{\s*\w+\s*\}\}", sql)
    if leftover:
        raise ValueError(f"unfilled template values: {leftover}")
    return sql


def run_layers(con: duckdb.DuckDBPyConnection, params: dict[str, str], log=print) -> None:
    con.execute(render((SQL / "macros.sql").read_text(), params))
    for layer in LAYERS:
        if layer == "clean":   # "as of" = date of the newest customer extract
            params["as_of"] = str(con.execute("SELECT max(snapshot_date) FROM stg_erp_customer_snapshots").fetchone()[0])
        t = time.perf_counter()
        files = sorted((SQL / layer).glob("*.sql"))
        for f in files:
            try:
                con.execute(render(f.read_text(), params))
            except duckdb.Error as e:
                raise RuntimeError(f"{layer}/{f.name} failed: {e}") from e
        log(f"  {layer:<8} {len(files):>2} files  {time.perf_counter() - t:5.2f}s")


def run_checks(con: duckdb.DuckDBPyConnection, params: dict[str, str]) -> list[Check]:
    checks = [Check.from_file(p) for p in sorted((SQL / "checks").glob("*.sql"))]
    con.execute("""CREATE OR REPLACE TABLE dq_results (
        check_name VARCHAR, severity VARCHAR, entity_key VARCHAR, detail VARCHAR)""")
    con.execute("CREATE OR REPLACE TABLE dq_checks (check_name VARCHAR, severity VARCHAR, description VARCHAR)")
    for c in checks:
        con.execute("INSERT INTO dq_checks VALUES (?, ?, ?)", [c.name, c.severity, c.description])
        body = render(c.sql, params).strip().rstrip(";")
        con.execute(f"""INSERT INTO dq_results
                        SELECT ?, ?, entity_key::VARCHAR, detail::VARCHAR FROM ({body})""",
                    [c.name, c.severity])
    con.execute("""CREATE OR REPLACE TABLE dq_summary AS
        SELECT c.check_name, c.severity, count(r.entity_key) AS failures, c.description,
               CASE c.severity WHEN 'error' THEN 0 WHEN 'warn' THEN 1 ELSE 2 END AS sort_order
        FROM dq_checks c LEFT JOIN dq_results r ON r.check_name = c.check_name
        GROUP BY c.check_name, c.severity, c.description""")
    return checks


def write_report(con, out: Path, params: dict[str, str]) -> str:
    rows = con.execute("""SELECT severity, check_name, description, failures
                          FROM dq_summary ORDER BY sort_order, check_name""").fetchall()
    lines = [f"# Data quality report (data as of {params['as_of']})", "",
             "| Severity | Check | Rows | What it means |", "|---|---|---:|---|"]
    for sev, name, desc, n in rows:
        lines.append(f"| {sev} | `{name}` | {n} | {desc} |")
    lines += ["", "Row-level detail: `output/dq_results.csv`.", ""]
    text = "\n".join(lines)
    (out / "dq_report.md").write_text(text)
    return text


def export(con, out: Path) -> None:
    marts = out / "marts"
    marts.mkdir(parents=True, exist_ok=True)
    for t in MARTS:
        con.execute(f"COPY {t} TO '{marts / (t + '.parquet')}' (FORMAT parquet)")
        con.execute(f"COPY {t} TO '{marts / (t + '.csv')}' (HEADER)")
    con.execute(f"COPY (SELECT * FROM dq_results ORDER BY severity, check_name, entity_key) "
                f"TO '{out / 'dq_results.csv'}' (HEADER)")
    con.execute(f"COPY (SELECT check_name, severity, failures, description FROM dq_summary "
                f"ORDER BY sort_order, check_name) TO '{out / 'dq_summary.csv'}' (HEADER)")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build the Ridgeline ERP + CRM warehouse.")
    ap.add_argument("--raw", type=Path, default=ROOT / "data" / "raw")
    ap.add_argument("--ref", type=Path, default=ROOT / "data" / "reference")
    ap.add_argument("--db", type=Path, default=ROOT / "data" / "warehouse.duckdb")
    ap.add_argument("--out", type=Path, default=ROOT / "output")
    args = ap.parse_args(argv)

    args.db.parent.mkdir(parents=True, exist_ok=True)
    args.out.mkdir(parents=True, exist_ok=True)
    params = {"raw_dir": args.raw.resolve().as_posix(), "ref_dir": args.ref.resolve().as_posix()}

    print(f"Building {args.db.name} from {args.raw}")
    with duckdb.connect(str(args.db)) as con:
        run_layers(con, params)
        run_checks(con, params)
        print(write_report(con, args.out, params))
        errors = con.execute("SELECT count(*) FROM dq_results WHERE severity = 'error'").fetchone()[0]
        if errors:
            print(f"STOPPED: {errors} error-level check failures. Nothing exported.", file=sys.stderr)
            return 1
        export(con, args.out)
    print(f"Marts written to {args.out / 'marts'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
