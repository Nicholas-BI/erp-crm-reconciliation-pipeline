CREATE OR REPLACE TABLE int_orders AS
SELECT
    order_num::INTEGER          AS order_num,
    cust_num::INTEGER           AS cust_num,
    parse_any_date(order_date)  AS order_date,
    trim(po_num)                AS po_num,
    upper(trim(rep_code))       AS rep_code,     -- some rows arrive as ' r03'
    trim(status)                AS status
FROM stg_erp_orders;
