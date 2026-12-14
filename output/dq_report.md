# Data quality report (data as of 2026-11-30)

| Severity | Check | Rows | What it means |
|---|---|---:|---|
| error | `mart_tieouts` | 0 | Marts add back to the fact table they came from (no rows lost or double counted). |
| error | `primary_keys_unique` | 0 | Every cleaned table is unique on its key. |
| error | `unparsed_values` | 0 | Dates, states and part references that the clean layer couldn't resolve. |
| warn | `address_regression` | 4 | Customers whose address was present in an earlier snapshot but blank in the latest extract. |
| warn | `crm_duplicate_companies` | 3 | ERP customers that more than one CRM company record points to. |
| warn | `crm_erp_id_not_found` | 2 | CRM companies with an ERP customer ID that doesn't exist in the ERP. |
| warn | `deal_amount_mismatch` | 5 | Closed-won deals whose amount differs from the linked ERP order total by more than 5%. |
| warn | `duplicate_order_lines` | 15 | Order lines that appear more than once in the ERP export (removed in the clean layer). |
| warn | `erp_customer_missing_in_crm` | 6 | ERP customers with invoiced sales and no CRM company, excluding house accounts. |
| warn | `orphan_invoice_lines` | 2 | Invoice lines whose order doesn't exist in the ERP. Quarantined, not counted in sales. |
| warn | `owner_rep_mismatch` | 5 | The CRM company owner isn't the sales rep on the ERP customer (commission attribution risk). |
| warn | `unmapped_rep_code` | 3 | ERP customers assigned to a rep code that has no CRM owner (commission held). |
| warn | `won_deal_without_order` | 4 | Deals marked closed-won more than 14 days ago with no ERP order found. |
| info | `crm_matched_by_name` | 6 | CRM companies with a blank ERP ID, matched on exact cleaned name and state. Add the ID in the CRM. |
| info | `crm_matched_fuzzy` | 2 | CRM companies matched on a near-identical name. Confirm, then add the ERP ID in the CRM. |
| info | `deal_matched_without_ref` | 8 | Won deals with no order number, linked to an order by customer, amount and date. |

Row-level detail: `output/dq_results.csv`.
