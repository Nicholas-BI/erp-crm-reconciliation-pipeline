-- The order-line export repeats some rows. Keep one copy and record what was removed.
CREATE OR REPLACE TABLE int_order_line_duplicates AS
SELECT order_num::INTEGER AS order_num, order_line::INTEGER AS order_line, count(*) AS copies
FROM stg_erp_order_lines
GROUP BY ALL
HAVING count(*) > 1;

CREATE OR REPLACE TABLE int_order_lines AS
SELECT DISTINCT
    order_num::INTEGER              AS order_num,
    order_line::INTEGER             AS order_line,
    upper(trim(part_num))           AS part_num,
    order_qty::DECIMAL(14, 3)       AS order_qty,
    unit_price::DECIMAL(12, 4)      AS unit_price,
    round(order_qty::DECIMAL(14, 3) * unit_price::DECIMAL(12, 4), 2) AS ext_price
FROM stg_erp_order_lines;

CREATE OR REPLACE TABLE int_order_totals AS
SELECT o.order_num, o.cust_num, o.order_date, o.rep_code, o.status,
       coalesce(sum(l.ext_price), 0)::DECIMAL(14, 2) AS order_total
FROM int_orders o
LEFT JOIN int_order_lines l USING (order_num)
GROUP BY ALL;
