-- name: erp_customer_missing_in_crm
-- severity: warn
-- description: ERP customers with invoiced sales and no CRM company, excluding house accounts.
SELECT e.cust_id AS entity_key, e.name || ', $' || sum(f.ext_price)::DECIMAL(14, 2) || ' invoiced' AS detail
FROM int_customers e
JOIN fct_invoice_lines f USING (cust_num)
WHERE e.cust_num NOT IN (SELECT cust_num FROM match_customers)
  AND e.rep_code <> 'HOUSE'
GROUP BY e.cust_id, e.name
