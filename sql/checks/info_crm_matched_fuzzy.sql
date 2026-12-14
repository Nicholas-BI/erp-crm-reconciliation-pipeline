-- name: crm_matched_fuzzy
-- severity: info
-- description: CRM companies matched on a near-identical name. Confirm, then add the ERP ID in the CRM.
SELECT company_id::VARCHAR AS entity_key,
       c.name || ' ~ ' || e.name || ' (score ' || m.match_score || ')' AS detail
FROM match_customers m JOIN int_customers e USING (cust_num)
JOIN int_crm_companies c USING (company_id)
WHERE m.match_method = 'fuzzy_name'
