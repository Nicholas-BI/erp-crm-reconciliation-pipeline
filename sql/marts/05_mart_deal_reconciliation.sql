-- Closed-won deals next to the ERP order they became.
CREATE OR REPLACE TABLE mart_deal_reconciliation AS
SELECT
    d.deal_id, d.deal_name, d.close_date, d.amount AS deal_amount,
    o.owner_name AS deal_owner,
    m.order_num, m.match_method,
    t.order_date, t.order_total,
    (d.amount - t.order_total)::DECIMAL(14, 2)                       AS amount_diff,
    round((d.amount - t.order_total) / nullif(t.order_total, 0), 4)  AS amount_diff_pct,
    CASE
        WHEN m.order_num IS NULL AND d.close_date < DATE '{{as_of}}' - 14 THEN 'Won, no ERP order'
        WHEN m.order_num IS NULL THEN 'Won, order not entered yet'
        WHEN abs(d.amount - t.order_total) > 0.05 * t.order_total THEN 'Amount differs > 5%'
        WHEN m.match_method = 'inferred' THEN 'Matched, add order number to deal'
        ELSE 'Matched'
    END AS status
FROM int_crm_deals d
LEFT JOIN match_deals m USING (deal_id)
LEFT JOIN int_order_totals t ON t.order_num = m.order_num
LEFT JOIN int_crm_owners o ON o.owner_id = d.owner_id
WHERE d.stage = 'closedwon'
ORDER BY status = 'Matched', d.close_date DESC, d.deal_id;
