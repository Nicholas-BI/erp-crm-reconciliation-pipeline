-- name: deal_amount_mismatch
-- severity: warn
-- description: Closed-won deals whose amount differs from the linked ERP order total by more than 5%.
SELECT deal_id::VARCHAR AS entity_key,
       'deal $' || deal_amount || ' vs order ' || order_num || ' $' || order_total AS detail
FROM mart_deal_reconciliation WHERE status = 'Amount differs > 5%'
