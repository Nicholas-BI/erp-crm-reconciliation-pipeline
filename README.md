# ERP and CRM reconciliation pipeline

[![tests](https://github.com/Nicholas-BI/erp-crm-reconciliation-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/Nicholas-BI/erp-crm-reconciliation-pipeline/actions/workflows/ci.yml) **Python 3.12 · DuckDB · SQL** · [Project write-up](https://nicholas-bi.github.io/portfolio-site/projects/erp-crm-pipeline.html) · Part of [Nicholas Kimber's portfolio](https://nicholas-bi.github.io/portfolio-site/)

A small, working data pipeline that pulls sales data out of an ERP and a CRM, finds where the two systems disagree, and builds reporting that sales and finance can trust: monthly sales, a customer reconciliation worklist, and a commission summary.

It runs end to end in about a second with Python, SQL and DuckDB, and every data-quality rule is backed by a test.

**All data here is fictional.** "Ridgeline Industrial Supply" is a made-up distributor. Every company, person, part and dollar figure is generated from a fixed random seed by [`generate/generate_data.py`](generate/generate_data.py).

![Data-quality report produced by the pipeline](docs/images/pipeline-dq-report.png)

*The data-quality report the pipeline writes after each run.*

## The problem

Most companies that run an ERP for orders and invoices and a CRM for sales activity end up with two versions of the truth:

- The same customer exists in both systems, but the CRM record is missing its ERP ID, carries a typo'd one, or was created twice.
- The CRM says one rep owns an account while the ERP pays commission to another.
- A deal is marked won in the CRM, but the order never reached the ERP, or it was entered at a different amount.
- Exports have their own problems: repeated rows, mixed date formats, "OH" next to "Ohio", and fields that go blank between one extract and the next.

Reports built straight on top of that data are wrong in ways nobody notices until a commission check or a forecast is off. This pipeline treats the mismatches as first-class output: it reports them, quarantines what it can't use, and refuses to publish numbers that don't tie out.

## What it produces

| Output | Grain | Used for |
|---|---|---|
| `mart_sales_monthly` | month × product group | Revenue, cost, gross profit and GP%, with credit memos netted in the month they post |
| `mart_customer_reconciliation` | one row per ERP customer, plus each CRM company that matched nothing | The cleanup worklist: how each record was matched, its status, and a plain-language list of issues |
| `mart_commission_monthly` | month × rep | Commission on invoiced gross profit, with a payout status (`Ready`, `Review: owner conflict`, `Hold: rep not in CRM roster`) |
| `mart_deal_reconciliation` | one row per closed-won deal | Each won deal next to the ERP order it became, and the amount difference |
| `output/dq_report.md`, `output/dq_results.csv` | one row per failed rule and record | What's wrong in the source systems, record by record |

Marts are written as Parquet (for Power BI or another tool) and CSV (to open anywhere).

## How it works

```mermaid
flowchart LR
    subgraph Sources
        E[ERP extracts<br/>customers, parts, orders,<br/>order lines, invoice lines]
        H[Earlier customer<br/>snapshots]
        C[CRM exports<br/>companies, deals, owners]
    end
    E & H & C --> S[staging<br/>load as text, rename]
    S --> K[clean<br/>types, dates, dedupe,<br/>state codes, name keys,<br/>snapshot recovery]
    K --> M[match<br/>CRM company → ERP customer<br/>won deal → ERP order]
    M --> T[marts<br/>sales, reconciliation,<br/>commission, deals]
    T --> Q{checks}
    Q -- error --> X[stop, export nothing]
    Q -- warn / info --> O[Parquet + CSV marts<br/>DQ report]
```

Each layer is a folder of plain SQL files in [`sql/`](sql), run in order by [`pipeline/run.py`](pipeline/run.py):

1. **staging**: read each CSV with every column as text and rename columns to one convention. Nothing is cast or dropped here, so a bad value can always be traced back to the file it came from.
2. **clean**: cast types, parse both date formats, trim and upper-case codes, map state names to codes, remove repeated export rows, and build a `name_key` for matching. Customer extracts are kept as dated snapshots; if an address is blank in the newest one, the last known good value is used and the row is flagged. Invoice lines with no matching order go to a quarantine table instead of disappearing.
3. **match**: link CRM companies to ERP customers in tiers, strongest evidence first: the stored ERP ID, then an exact cleaned name in the same state, then a near-identical name (Jaro-Winkler ≥ 0.93) in the same city, only against customers nothing else has claimed. Closed-won deals link to orders by the order number on the deal, or, when it's missing, by customer, amount within 2% and a close date near the order date.
4. **marts**: the four tables above.
5. **checks**: each file in [`sql/checks/`](sql/checks) is one rule with a header (name, severity, description) and a query that returns the records that break it.

## Data quality rules

Two kinds of rule, handled differently on purpose:

- **`error`** rules protect the pipeline itself: keys are unique, every date and state parsed, every invoiced part exists, and the marts add back to the fact table (and the fact table plus quarantine adds back to the raw invoice file). If any returns a row, the run stops and nothing is exported. A wrong number is worse than a late one.
- **`warn`** and **`info`** rules are problems in the source systems. They don't stop the run; they're reported so the people who own the ERP and CRM can fix them.

The generator plants known defects and writes an answer key, [`data/planted_issues.json`](data/planted_issues.json). The test suite proves each rule finds exactly those records, no more and no fewer.

| Rule | Severity | Catches | Planted |
|---|---|---|---:|
| `duplicate_order_lines` | warn | Order lines repeated in the ERP export | 15 |
| `orphan_invoice_lines` | warn | Invoice lines for orders that don't exist (quarantined) | 2 |
| `address_regression` | warn | Addresses present last month, blank now (recovered) | 4 |
| `crm_erp_id_not_found` | warn | CRM records with an ERP ID that doesn't exist | 2 |
| `crm_duplicate_companies` | warn | Customers with two CRM records | 3 |
| `erp_customer_missing_in_crm` | warn | Buying customers the CRM doesn't have | 6 |
| `owner_rep_mismatch` | warn | CRM owner isn't the ERP sales rep | 5 |
| `unmapped_rep_code` | warn | Customers on a rep code with no CRM owner | 3 |
| `deal_amount_mismatch` | warn | Won deal and ERP order differ by more than 5% | 5 |
| `won_deal_without_order` | warn | Won more than 14 days ago, no ERP order | 4 |
| `crm_matched_by_name` | info | Matched on exact name; add the ERP ID in the CRM | 6 |
| `crm_matched_fuzzy` | info | Matched on a near-identical name; confirm it | 2 |
| `deal_matched_without_ref` | info | Deal linked to an order without an order number | 8 |

## Design choices

- **SQL for the logic, Python for the plumbing.** The transformations are where the business rules live, so they're in SQL anyone on a data team can read and review. Python only runs files in order, fills in paths, and handles exit codes.
- **DuckDB.** It reads CSV and writes Parquet natively, needs no server, and the same SQL would move to a warehouse with small changes. The whole build is one file you can open and query.
- **Everything as text in staging.** Casting at load time hides bad values in errors or nulls. Casting in the clean layer, on purpose, makes every conversion visible and testable.
- **Match in tiers and record how.** A reconciliation people can act on has to say *why* two records were linked. Every match carries its method and score, and anything weaker than an exact ID becomes a cleanup item for the CRM, not a silent fix.
- **Quarantine, don't drop.** Rows the pipeline can't use are kept in their own table and counted in the tie-out, so totals always explain themselves.
- **Snapshots of master data.** Keeping dated customer extracts makes it possible to notice when data disappears and to put it back.
- **Commission rules in one place.** The rate and the house-account rule live in `dim_reps`. Conflicts don't block a payout run; they set a status so someone reviews them.

## How to run

Requires Python 3.10+.

```bash
python -m pip install -r requirements.txt
python generate/generate_data.py      # writes data/raw/*.csv and the answer key (already included)
python -m pipeline.run                # builds data/warehouse.duckdb and output/
python -m pytest                      # 34 tests
```

Or `make all`. To poke around afterwards:

```bash
python -c "import duckdb; print(duckdb.connect('data/warehouse.duckdb').sql('FROM mart_commission_monthly LIMIT 10'))"
```

## Layout

```
generate/generate_data.py   fictional ERP + CRM data with planted defects
data/raw/                   the generated extracts (CSV), history/ holds the earlier snapshot
data/reference/             state codes
data/planted_issues.json    answer key for the tests
sql/macros.sql              name_key, parse_any_date, blank_to_null
sql/staging|clean|match|marts|checks/
pipeline/run.py             runs the layers and checks, writes the report and marts
tests/                      rule-by-rule tests against the answer key, unit tests, run guards
output/                     marts (Parquet, CSV) and the data quality report
```

## Next steps for production

- Pull from the ERP and CRM APIs on a schedule instead of reading CSV extracts, with incremental loads keyed on last-modified dates.
- Write cleanup items back to where they get fixed: a CRM task for each missing ERP ID, an email digest of owner conflicts before commission close.
- Keep `dq_results` history so the trend in data quality is visible, not just today's count.
- Move commission rates and plan rules into a maintained table with effective dates.
- Point a Power BI model at the Parquet marts, with row-level security so each rep sees only their own commission. The companion [Ridgeline Sales Power BI project](https://github.com/Nicholas-BI/ridgeline-sales-powerbi) is built on this pipeline's output.

## About the data

The generator models about two years of activity for a fictional distributor of fasteners and MRO supplies: 140 customers, 85 parts in six product groups, about 2,700 orders, 9,000 invoice lines, 160 CRM companies and 200 deals, with seasonality, a growth trend, a few large accounts, discounts and credit memos. Names are random combinations of common words, and city names are real places used only for realism. Any resemblance to a real business is coincidence.

---

Part of the portfolio of Nicholas Kimber, systems analyst and Power BI developer: [project write-up](https://nicholas-bi.github.io/portfolio-site/projects/erp-crm-pipeline.html) · [portfolio site](https://nicholas-bi.github.io/portfolio-site/).

## License

MIT. See [LICENSE](LICENSE).

## Author

Built by Nicholas Kimber, systems analyst and Power BI developer. More projects and my resume are on my [portfolio site](https://nicholas-bi.github.io/portfolio-site/), and I'm on [LinkedIn](https://www.linkedin.com/in/nicholas-kimber-12b73a276).
