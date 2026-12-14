CREATE OR REPLACE TABLE stg_erp_orders AS
SELECT OrderNum AS order_num, CustNum AS cust_num, OrderDate AS order_date,
       PONum AS po_num, SalesRepCode AS rep_code, OrderStatus AS status
FROM read_csv('{{raw_dir}}/erp_orders.csv', all_varchar = true);
