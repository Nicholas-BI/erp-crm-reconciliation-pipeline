-- name: crm_duplicate_companies
-- severity: warn
-- description: ERP customers that more than one CRM company record points to.
SELECT e.cust_id AS entity_key, e.name || ': CRM ' || string_agg(m.company_id::VARCHAR, ', ' ORDER BY m.company_id) AS detail
FROM match_customers m JOIN int_customers e USING (cust_num)
GROUP BY e.cust_id, e.name HAVING count(*) > 1
