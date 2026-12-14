-- name: crm_matched_by_name
-- severity: info
-- description: CRM companies with a blank ERP ID, matched on exact cleaned name and state. Add the ID in the CRM.
SELECT company_id::VARCHAR AS entity_key, 'matched ' || e.cust_id AS detail
FROM match_customers m JOIN int_customers e USING (cust_num)
JOIN int_crm_companies c USING (company_id)
WHERE m.match_method = 'name_state' AND c.erp_customer_id IS NULL
