-- name: unparsed_values
-- severity: error
-- description: Dates, states and part references that the clean layer couldn't resolve.
SELECT 'order ' || order_num AS entity_key, 'order date not parsed' AS detail FROM int_orders WHERE order_date IS NULL
UNION ALL SELECT 'invoice ' || invoice_num, 'invoice date not parsed' FROM int_invoice_lines WHERE invoice_date IS NULL
UNION ALL SELECT 'company ' || company_id, 'unknown state ' || state_raw FROM int_crm_companies WHERE state IS NULL
UNION ALL SELECT 'deal ' || deal_id, 'close date not parsed' FROM int_crm_deals WHERE close_date IS NULL
UNION ALL SELECT 'invoice ' || invoice_num || '-' || invoice_line, 'part ' || part_num || ' not in part master'
          FROM fct_invoice_lines WHERE prod_group IS NULL
