-- Sales reps as the ERP knows them, with their CRM owner where one exists.
CREATE OR REPLACE TABLE dim_reps AS
WITH codes AS (
    SELECT rep_code FROM int_customers
    UNION SELECT rep_code FROM int_orders
)
SELECT
    c.rep_code,
    coalesce(o.owner_name, 'Unmapped rep ' || c.rep_code) AS rep_name,
    o.owner_id,
    CASE WHEN c.rep_code = 'HOUSE' THEN 0.00 ELSE 0.10 END AS commission_rate,  -- 10% of invoiced gross profit
    o.owner_id IS NOT NULL AS in_crm_roster
FROM codes c
LEFT JOIN int_crm_owners o ON o.erp_rep_code = c.rep_code;
