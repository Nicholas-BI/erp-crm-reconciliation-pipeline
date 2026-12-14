-- name: mart_tieouts
-- severity: error
-- description: Marts add back to the fact table they came from (no rows lost or double counted).
WITH f AS (SELECT sum(ext_price) AS rev, sum(gross_profit) AS gp FROM fct_invoice_lines),
     s AS (SELECT sum(revenue) AS rev, sum(gross_profit) AS gp FROM mart_sales_monthly),
     c AS (SELECT sum(invoiced_revenue) AS rev, sum(gross_profit) AS gp FROM mart_commission_monthly),
     raw AS (SELECT sum(ext_price) AS rev FROM int_invoice_lines),
     q AS (SELECT coalesce(sum(ext_price), 0) AS rev FROM quarantine_invoice_lines)
SELECT 'mart_sales_monthly' AS entity_key, 'revenue ' || s.rev || ' vs fact ' || f.rev AS detail
FROM f, s WHERE s.rev <> f.rev OR s.gp <> f.gp
UNION ALL
SELECT 'mart_commission_monthly', 'revenue ' || c.rev || ' vs fact ' || f.rev
FROM f, c WHERE c.rev <> f.rev OR c.gp <> f.gp
UNION ALL
SELECT 'fct_invoice_lines', 'fact + quarantine ' || (f.rev + q.rev) || ' vs all invoice lines ' || raw.rev
FROM f, q, raw WHERE f.rev + q.rev <> raw.rev
UNION ALL
SELECT 'mart_customer_reconciliation', 'ERP customers ' || (SELECT count(*) FROM mart_customer_reconciliation WHERE erp_cust_id IS NOT NULL)
       || ' vs ' || (SELECT count(*) FROM int_customers)
WHERE (SELECT count(*) FROM mart_customer_reconciliation WHERE erp_cust_id IS NOT NULL) <> (SELECT count(*) FROM int_customers)
