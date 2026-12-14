-- name: owner_rep_mismatch
-- severity: warn
-- description: The CRM company owner isn't the sales rep on the ERP customer (commission attribution risk).
SELECT e.cust_id AS entity_key,
       'ERP rep ' || e.rep_code || ', CRM owner ' || coalesce(o.erp_rep_code, '(none)') AS detail
FROM int_customers e
JOIN match_customers m USING (cust_num)
JOIN int_crm_companies c USING (company_id)
LEFT JOIN int_crm_owners o USING (owner_id)
JOIN dim_reps r ON r.rep_code = e.rep_code AND r.in_crm_roster
WHERE o.erp_rep_code IS DISTINCT FROM e.rep_code
GROUP BY ALL
