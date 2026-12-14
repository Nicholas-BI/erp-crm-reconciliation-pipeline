CREATE OR REPLACE TABLE stg_erp_order_lines AS
SELECT OrderNum AS order_num, OrderLine AS order_line, PartNum AS part_num,
       OrderQty AS order_qty, UnitPrice AS unit_price
FROM read_csv('{{raw_dir}}/erp_order_lines.csv', all_varchar = true);
