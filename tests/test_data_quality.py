"""The checks must find every defect the generator planted, and nothing else."""
import pytest

PLANTED_CHECKS = [
    "address_regression", "crm_duplicate_companies", "crm_erp_id_not_found",
    "deal_amount_mismatch", "duplicate_order_lines", "erp_customer_missing_in_crm",
    "orphan_invoice_lines", "owner_rep_mismatch", "unmapped_rep_code",
    "won_deal_without_order", "crm_matched_by_name", "crm_matched_fuzzy",
    "deal_matched_without_ref",
]


@pytest.mark.parametrize("check", PLANTED_CHECKS)
def test_check_finds_exactly_the_planted_rows(con, planted, check):
    found = {r[0] for r in con.execute(
        "SELECT entity_key FROM dq_results WHERE check_name = ?", [check]).fetchall()}
    assert found == set(planted[check])


def test_every_check_has_an_answer_key(con):
    names = {r[0] for r in con.execute("SELECT check_name FROM dq_checks WHERE severity <> 'error'").fetchall()}
    assert names == set(PLANTED_CHECKS)


def test_no_error_level_failures(con):
    assert con.execute("SELECT count(*) FROM dq_results WHERE severity = 'error'").fetchone()[0] == 0


def test_crm_only_records_are_the_prospects(con, planted):
    rows = con.execute("SELECT crm_company_ids FROM mart_customer_reconciliation WHERE status = 'CRM only'").fetchall()
    assert {r[0] for r in rows} == set(planted["crm_only_prospects"])


def test_recovered_addresses_match_prior_snapshot(con, planted):
    rows = con.execute("""
        SELECT c.cust_id, c.address1 = s.address1 AND c.city = s.city AND c.zip = s.zip
        FROM int_customers c
        JOIN int_customer_snapshots s USING (cust_num)
        WHERE c.address_recovered AND s.snapshot_date = c.address_recovered_from
    """).fetchall()
    assert {r[0] for r in rows} == set(planted["address_regression"])
    assert all(r[1] for r in rows)
