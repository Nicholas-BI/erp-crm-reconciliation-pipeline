-- name: duplicate_order_lines
-- severity: warn
-- description: Order lines that appear more than once in the ERP export (removed in the clean layer).
SELECT order_num || '-' || order_line AS entity_key, copies || ' copies in export' AS detail
FROM int_order_line_duplicates
