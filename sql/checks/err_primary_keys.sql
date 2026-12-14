-- name: primary_keys_unique
-- severity: error
-- description: Every cleaned table is unique on its key.
SELECT 'int_customers ' || cust_num AS entity_key, count(*) || ' rows' AS detail FROM int_customers GROUP BY cust_num HAVING count(*) > 1
UNION ALL SELECT 'int_orders ' || order_num, count(*) || ' rows' FROM int_orders GROUP BY order_num HAVING count(*) > 1
UNION ALL SELECT 'int_order_lines ' || order_num || '-' || order_line, count(*) || ' rows' FROM int_order_lines GROUP BY order_num, order_line HAVING count(*) > 1
UNION ALL SELECT 'int_invoice_lines ' || invoice_num || '-' || invoice_line, count(*) || ' rows' FROM int_invoice_lines GROUP BY invoice_num, invoice_line HAVING count(*) > 1
UNION ALL SELECT 'match_customers ' || company_id, count(*) || ' matches' FROM match_customers GROUP BY company_id HAVING count(*) > 1
UNION ALL SELECT 'match_deals order ' || order_num, count(*) || ' deals' FROM match_deals GROUP BY order_num HAVING count(*) > 1
