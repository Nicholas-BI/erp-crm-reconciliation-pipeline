-- name: won_deal_without_order
-- severity: warn
-- description: Deals marked closed-won more than 14 days ago with no ERP order found.
SELECT deal_id::VARCHAR AS entity_key, deal_name || ', $' || deal_amount || ', closed ' || close_date AS detail
FROM mart_deal_reconciliation WHERE status = 'Won, no ERP order'
