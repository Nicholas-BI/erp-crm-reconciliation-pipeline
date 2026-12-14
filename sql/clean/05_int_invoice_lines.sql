CREATE OR REPLACE TABLE int_invoice_lines AS
SELECT
    invoice_num::INTEGER            AS invoice_num,
    invoice_line::INTEGER           AS invoice_line,
    parse_any_date(invoice_date)    AS invoice_date,
    upper(trim(invoice_type))       AS invoice_type,          -- INV or CM (credit memo)
    order_num::INTEGER              AS order_num,
    order_line::INTEGER             AS order_line,
    upper(trim(part_num))           AS part_num,
    ship_qty::DECIMAL(14, 3)        AS ship_qty,
    unit_price::DECIMAL(12, 4)      AS unit_price,
    unit_cost::DECIMAL(12, 4)       AS unit_cost,
    round(ship_qty::DECIMAL(14, 3) * unit_price::DECIMAL(12, 4), 2) AS ext_price,
    round(ship_qty::DECIMAL(14, 3) * unit_cost::DECIMAL(12, 4), 2)  AS ext_cost
FROM stg_erp_invoice_lines;

-- Lines whose order isn't in the ERP order table are set aside, not silently dropped.
CREATE OR REPLACE TABLE quarantine_invoice_lines AS
SELECT i.*, 'order not found' AS reason
FROM int_invoice_lines i
ANTI JOIN int_orders o USING (order_num);

-- The invoiced-sales fact table everything downstream is built on.
CREATE OR REPLACE TABLE fct_invoice_lines AS
SELECT
    i.*,
    ext_price - ext_cost            AS gross_profit,
    date_trunc('month', i.invoice_date)::DATE AS invoice_month,
    o.cust_num,
    o.rep_code                      AS order_rep_code,
    p.prod_group
FROM int_invoice_lines i
JOIN int_orders o USING (order_num)
LEFT JOIN int_parts p USING (part_num);
