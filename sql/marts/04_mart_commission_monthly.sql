-- Commission on invoiced gross profit, by rep and month.
-- Rules (made up for this sample): the rep on the ERP order is paid; 10% of gross profit;
-- house accounts earn nothing; credit memos claw back in the month they post;
-- a rep code the CRM roster doesn't know is calculated but held for review.
CREATE OR REPLACE TABLE mart_commission_monthly AS
WITH owner_conflicts AS (   -- customers whose CRM owner isn't the ERP rep
    SELECT DISTINCT erp_cust_id
    FROM mart_customer_reconciliation
    WHERE issues LIKE '%CRM owner differs from ERP rep%'
),
lines AS (
    SELECT f.*, e.cust_id,
           e.cust_id IN (SELECT erp_cust_id FROM owner_conflicts) AS owner_conflict
    FROM fct_invoice_lines f
    JOIN int_customers e USING (cust_num)
)
SELECT
    l.invoice_month                                  AS month,
    l.order_rep_code                                 AS rep_code,
    r.rep_name,
    sum(l.ext_price)::DECIMAL(14, 2)                 AS invoiced_revenue,
    sum(l.gross_profit)::DECIMAL(14, 2)              AS gross_profit,
    round(sum(l.gross_profit) / nullif(sum(l.ext_price), 0), 4) AS gp_pct,
    r.commission_rate,
    round(sum(l.gross_profit) * r.commission_rate, 2)::DECIMAL(14, 2) AS commission,
    sum(CASE WHEN l.invoice_type = 'CM' THEN l.gross_profit ELSE 0 END)::DECIMAL(14, 2) AS clawback_gp,
    count(DISTINCT CASE WHEN l.owner_conflict THEN l.cust_id END) AS customers_with_owner_conflict,
    CASE WHEN NOT r.in_crm_roster THEN 'Hold: rep not in CRM roster'
         WHEN count(DISTINCT CASE WHEN l.owner_conflict THEN l.cust_id END) > 0 THEN 'Review: owner conflict'
         ELSE 'Ready' END                            AS payout_status
FROM lines l
JOIN dim_reps r ON r.rep_code = l.order_rep_code
GROUP BY l.invoice_month, l.order_rep_code, r.rep_name, r.commission_rate, r.in_crm_roster
ORDER BY month, rep_code;
