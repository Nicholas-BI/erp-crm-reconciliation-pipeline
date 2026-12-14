-- Link each CRM company to an ERP customer, strongest evidence first:
--   1. erp_id      the ERP customer ID stored on the CRM record, when it exists in the ERP
--   2. name_state  identical cleaned name in the same state
--   3. fuzzy_name  near-identical cleaned name (Jaro-Winkler >= 0.93) in the same city and state,
--                  only against ERP customers nothing else has claimed
-- Each later tier only sees companies the earlier tiers couldn't place.
CREATE OR REPLACE TABLE match_customers AS
WITH by_id AS (
    SELECT c.company_id, e.cust_num, 'erp_id' AS match_method, 1.0 AS match_score
    FROM int_crm_companies c
    JOIN int_customers e ON e.cust_id = c.erp_customer_id
),
by_name AS (
    SELECT c.company_id, e.cust_num, 'name_state' AS match_method, 1.0 AS match_score
    FROM int_crm_companies c
    JOIN int_customers e ON e.name_key = c.name_key AND e.state = c.state
    WHERE c.company_id NOT IN (SELECT company_id FROM by_id)
    QUALIFY count(*) OVER (PARTITION BY c.company_id) = 1      -- ambiguous names don't auto-match
),
claimed AS (
    SELECT cust_num FROM by_id UNION SELECT cust_num FROM by_name
),
fuzzy_candidates AS (
    SELECT c.company_id, e.cust_num,
           jaro_winkler_similarity(c.name_key, e.name_key) AS score
    FROM int_crm_companies c
    JOIN int_customers e
      ON e.state = c.state AND lower(e.city) = lower(c.city)
    WHERE c.company_id NOT IN (SELECT company_id FROM by_id UNION SELECT company_id FROM by_name)
      AND e.cust_num NOT IN (SELECT cust_num FROM claimed)
),
by_fuzzy AS (
    SELECT company_id, cust_num, 'fuzzy_name' AS match_method, round(score, 3) AS match_score
    FROM fuzzy_candidates
    WHERE score >= 0.93
    QUALIFY row_number() OVER (PARTITION BY company_id ORDER BY score DESC) = 1
)
SELECT * FROM by_id
UNION ALL SELECT * FROM by_name
UNION ALL SELECT * FROM by_fuzzy;
