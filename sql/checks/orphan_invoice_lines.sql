-- name: orphan_invoice_lines
-- severity: warn
-- description: Invoice lines whose order doesn't exist in the ERP. Quarantined, not counted in sales.
SELECT invoice_num || '-' || invoice_line AS entity_key,
       'order ' || order_num || ', $' || ext_price AS detail
FROM quarantine_invoice_lines
