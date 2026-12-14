-- Link closed-won CRM deals to ERP orders.
--   1. order_ref   the order number typed on the deal
--   2. inferred    no order number: same customer, total within 2%, ordered 3 days before to
--                  21 days after the close date; nearest date wins; each order used once
CREATE OR REPLACE TABLE match_deals AS
WITH won AS (
    SELECT d.*, m.cust_num
    FROM int_crm_deals d
    LEFT JOIN match_customers m USING (company_id)
    WHERE d.stage = 'closedwon'
),
by_ref AS (
    SELECT w.deal_id, o.order_num, 'order_ref' AS match_method
    FROM won w JOIN int_order_totals o ON o.order_num = w.erp_order_num
),
candidates AS (
    SELECT w.deal_id, o.order_num,
           abs(o.order_date - w.close_date) AS day_gap
    FROM won w
    JOIN int_order_totals o
      ON o.cust_num = w.cust_num
     AND o.status <> 'Cancelled'
     AND o.order_date BETWEEN w.close_date - 3 AND w.close_date + 21
     AND abs(o.order_total - w.amount) <= 0.02 * w.amount
    WHERE w.erp_order_num IS NULL
      AND o.order_num NOT IN (SELECT order_num FROM by_ref)
),
inferred AS (
    SELECT deal_id, order_num, 'inferred' AS match_method
    FROM candidates
    QUALIFY row_number() OVER (PARTITION BY deal_id ORDER BY day_gap, order_num) = 1
        AND row_number() OVER (PARTITION BY order_num ORDER BY day_gap, deal_id) = 1
)
SELECT * FROM by_ref
UNION ALL SELECT * FROM inferred;
