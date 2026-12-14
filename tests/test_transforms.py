"""Unit tests for the SQL helpers and the business rules in the marts."""
import csv
from decimal import Decimal

import duckdb
import pytest

from pipeline.run import SQL


@pytest.fixture(scope="module")
def mem():
    c = duckdb.connect()
    c.execute((SQL / "macros.sql").read_text())
    return c


@pytest.mark.parametrize("raw, key", [
    ("SUMMIT TOOL & DIE, INC.", "summit tool and die"),
    ("Summit Tool and Die", "summit tool and die"),
    ("  Granite   Castings LLC ", "granite castings"),
    ("The Cobalt Company", "cobalt"),
    ("Pioneer Co-Op Corp.", "pioneer op"),       # 'co' is a suffix word, even mid-name
    (None, ""),
])
def test_name_key(mem, raw, key):
    assert mem.execute("SELECT name_key(?)", [raw]).fetchone()[0] == key


@pytest.mark.parametrize("raw, iso", [("2026-03-04", "2026-03-04"), ("03/04/2026", "2026-03-04"),
                                      (" 2025-12-31 ", "2025-12-31"), ("31/12/2025", None), ("", None)])
def test_parse_any_date(mem, raw, iso):
    got = mem.execute("SELECT parse_any_date(?)::VARCHAR", [raw]).fetchone()[0]
    assert got == iso


def test_revenue_ties_to_raw_csv(con, built, planted):
    """Sales in the mart equal the raw invoice file, minus the quarantined orphan lines."""
    orphans = set(planted["orphan_invoice_lines"])
    total = Decimal("0")
    with open(built / "data" / "raw" / "erp_invoice_lines.csv") as f:
        for r in csv.DictReader(f):
            if f'{r["InvoiceNum"]}-{r["InvoiceLine"]}' not in orphans:
                total += round(Decimal(r["ShipQty"]) * Decimal(r["UnitPrice"]), 2)
    assert con.execute("SELECT sum(revenue) FROM mart_sales_monthly").fetchone()[0] == total


def test_commission_is_ten_percent_of_gp_and_zero_for_house(con):
    rows = con.execute("SELECT rep_code, gross_profit, commission FROM mart_commission_monthly").fetchall()
    for rep, gp, commission in rows:
        expected = Decimal("0.00") if rep == "HOUSE" else round(gp * Decimal("0.10"), 2)
        assert abs(commission - expected) <= Decimal("0.01"), (rep, gp, commission)


def test_unmapped_rep_commission_is_held(con):
    statuses = {r[0] for r in con.execute(
        "SELECT DISTINCT payout_status FROM mart_commission_monthly WHERE rep_code = 'R07'").fetchall()}
    assert statuses == {"Hold: rep not in CRM roster"}


def test_credit_memos_reduce_revenue(con):
    cm = con.execute("SELECT sum(credit_memos) FROM mart_sales_monthly").fetchone()[0]
    assert cm < 0
