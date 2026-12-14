CREATE OR REPLACE TABLE stg_erp_invoice_lines AS
SELECT InvoiceNum AS invoice_num, InvoiceLine AS invoice_line, InvoiceDate AS invoice_date,
       InvoiceType AS invoice_type, OrderNum AS order_num, OrderLine AS order_line,
       PartNum AS part_num, ShipQty AS ship_qty, UnitPrice AS unit_price, UnitCost AS unit_cost
FROM read_csv('{{raw_dir}}/erp_invoice_lines.csv', all_varchar = true);
