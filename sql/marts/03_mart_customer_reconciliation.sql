-- One row per ERP customer, plus one per CRM company that matched nothing.
-- This is the worklist a sales-ops or CRM admin would use to clean up both systems.
CREATE OR REPLACE TABLE mart_customer_reconciliation AS
WITH crm AS (
    SELECT m.cust_num, c.company_id, c.name, c.erp_customer_id, m.match_method, m.match_score,
           o.erp_rep_code AS crm_owner_rep_code, o.owner_name AS crm_owner
    FROM match_customers m
    JOIN int_crm_companies c USING (company_id)
    LEFT JOIN int_crm_owners o USING (owner_id)
),
crm_rollup AS (
    SELECT cust_num,
           count(*)                                        AS crm_records,
           string_agg(company_id::VARCHAR, ', ' ORDER BY company_id) AS crm_company_ids,
           min(name)                                       AS crm_name,
           -- the weakest link decides how the match is reported
           CASE WHEN bool_or(match_method = 'fuzzy_name') THEN 'fuzzy_name'
                WHEN bool_or(match_method = 'name_state') THEN 'name_state'
                ELSE 'erp_id' END                          AS match_method,
           min(match_score)                                AS match_score,
           bool_or(erp_customer_id IS NOT NULL AND match_method <> 'erp_id') AS crm_has_bad_erp_id,
           min(crm_owner_rep_code)                         AS crm_owner_rep_code,
           min(crm_owner)                                  AS crm_owner,
           count(DISTINCT crm_owner_rep_code)              AS distinct_owners
    FROM crm
    GROUP BY cust_num
),
revenue AS (
    SELECT cust_num, sum(ext_price)::DECIMAL(14, 2) AS revenue_ltm
    FROM fct_invoice_lines
    WHERE invoice_date > DATE '{{as_of}}' - INTERVAL 12 MONTH
    GROUP BY cust_num
),
won AS (
    SELECT m.cust_num, sum(d.amount)::DECIMAL(14, 2) AS won_deals_ltm
    FROM int_crm_deals d JOIN match_customers m USING (company_id)
    WHERE d.stage = 'closedwon' AND d.close_date > DATE '{{as_of}}' - INTERVAL 12 MONTH
    GROUP BY m.cust_num
),
erp_side AS (
    SELECT
        e.cust_id                          AS record_key,
        e.cust_id                          AS erp_cust_id,
        e.name                             AS erp_name,
        r.crm_company_ids,
        r.crm_name,
        coalesce(r.match_method, 'none')   AS match_method,
        r.match_score,
        e.rep_code                         AS erp_rep_code,
        dr.rep_name                        AS erp_rep,
        r.crm_owner_rep_code,
        r.crm_owner,
        coalesce(v.revenue_ltm, 0)         AS revenue_ltm,
        coalesce(w.won_deals_ltm, 0)       AS won_deals_ltm,
        CASE
            WHEN r.cust_num IS NULL                 THEN 'ERP only'
            WHEN r.crm_records > 1                  THEN 'CRM duplicate'
            WHEN r.match_method <> 'erp_id' OR r.crm_has_bad_erp_id THEN 'Matched, fix CRM ERP ID'
            ELSE 'Matched'
        END AS status,
        concat_ws('; ',
            CASE WHEN r.cust_num IS NULL AND coalesce(v.revenue_ltm, 0) <> 0 THEN 'buying customer missing from CRM' END,
            CASE WHEN r.crm_records > 1 THEN r.crm_records || ' CRM records' END,
            CASE WHEN r.crm_has_bad_erp_id THEN 'CRM ERP ID points to no customer' END,
            CASE WHEN r.match_method IN ('name_state', 'fuzzy_name') AND NOT r.crm_has_bad_erp_id THEN 'CRM ERP ID blank' END,
            CASE WHEN dr.in_crm_roster AND r.crm_owner_rep_code IS DISTINCT FROM e.rep_code AND r.cust_num IS NOT NULL
                 THEN 'CRM owner differs from ERP rep' END,
            CASE WHEN NOT dr.in_crm_roster THEN 'ERP rep not in CRM roster' END,
            CASE WHEN e.address_recovered THEN 'address blank in latest extract (recovered)' END
        ) AS issues
    FROM int_customers e
    LEFT JOIN crm_rollup r USING (cust_num)
    LEFT JOIN revenue v USING (cust_num)
    LEFT JOIN won w USING (cust_num)
    LEFT JOIN dim_reps dr ON dr.rep_code = e.rep_code
),
crm_only AS (
    SELECT
        'CRM-' || c.company_id             AS record_key,
        NULL                               AS erp_cust_id,
        NULL                               AS erp_name,
        c.company_id::VARCHAR              AS crm_company_ids,
        c.name                             AS crm_name,
        'none'                             AS match_method,
        NULL::DOUBLE                       AS match_score,
        NULL                               AS erp_rep_code,
        NULL                               AS erp_rep,
        o.erp_rep_code                     AS crm_owner_rep_code,
        o.owner_name                       AS crm_owner,
        0                                  AS revenue_ltm,
        0                                  AS won_deals_ltm,
        'CRM only'                         AS status,
        CASE WHEN c.erp_customer_id IS NOT NULL THEN 'CRM ERP ID points to no customer'
             ELSE 'prospect (' || c.lifecycle_stage || ')' END AS issues
    FROM int_crm_companies c
    LEFT JOIN int_crm_owners o USING (owner_id)
    WHERE c.company_id NOT IN (SELECT company_id FROM match_customers)
)
SELECT * FROM erp_side
UNION ALL BY NAME
SELECT * FROM crm_only
ORDER BY status = 'Matched', revenue_ltm DESC;
