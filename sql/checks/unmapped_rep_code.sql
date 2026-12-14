-- name: unmapped_rep_code
-- severity: warn
-- description: ERP customers assigned to a rep code that has no CRM owner (commission held).
SELECT e.cust_id AS entity_key, 'rep code ' || e.rep_code AS detail
FROM int_customers e JOIN dim_reps r ON r.rep_code = e.rep_code
WHERE NOT r.in_crm_roster
