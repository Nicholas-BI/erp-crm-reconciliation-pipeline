-- name: deal_matched_without_ref
-- severity: info
-- description: Won deals with no order number, linked to an order by customer, amount and date.
SELECT deal_id::VARCHAR AS entity_key, 'inferred order ' || order_num AS detail
FROM match_deals WHERE match_method = 'inferred'
