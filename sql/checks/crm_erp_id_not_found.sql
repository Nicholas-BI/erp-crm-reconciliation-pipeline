-- name: crm_erp_id_not_found
-- severity: warn
-- description: CRM companies with an ERP customer ID that doesn't exist in the ERP.
SELECT c.company_id::VARCHAR AS entity_key, c.name || ' has ERP ID ' || c.erp_customer_id AS detail
FROM int_crm_companies c
WHERE c.erp_customer_id IS NOT NULL
  AND c.erp_customer_id NOT IN (SELECT cust_id FROM int_customers)
