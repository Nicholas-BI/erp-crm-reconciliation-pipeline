-- Invoiced sales by month and product group. Credit memos net out in the month they post.
CREATE OR REPLACE TABLE mart_sales_monthly AS
SELECT
    invoice_month                                   AS month,
    coalesce(prod_group, 'Unknown')                 AS prod_group,
    sum(ext_price)::DECIMAL(14, 2)                  AS revenue,
    sum(ext_cost)::DECIMAL(14, 2)                   AS cost,
    sum(gross_profit)::DECIMAL(14, 2)               AS gross_profit,
    round(sum(gross_profit) / nullif(sum(ext_price), 0), 4) AS gp_pct,
    count(DISTINCT order_num)                       AS orders,
    count(DISTINCT cust_num)                        AS customers,
    sum(CASE WHEN invoice_type = 'CM' THEN ext_price ELSE 0 END)::DECIMAL(14, 2) AS credit_memos
FROM fct_invoice_lines
GROUP BY ALL
ORDER BY month, prod_group;
