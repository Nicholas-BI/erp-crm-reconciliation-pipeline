-- Every dated customer extract (current and history), stacked, with its snapshot date.
CREATE OR REPLACE TABLE stg_erp_customer_snapshots AS
SELECT
    CustNum      AS cust_num,
    CustID       AS cust_id,
    Name         AS name,
    Address1     AS address1,
    City         AS city,
    State        AS state,
    Zip          AS zip,
    SalesRepCode AS rep_code,
    TermsCode    AS terms_code,
    CreatedDate  AS created_date,
    regexp_extract(filename, '(\d{4}-\d{2}-\d{2})', 1)::DATE AS snapshot_date
FROM read_csv(['{{raw_dir}}/erp_customers_*.csv', '{{raw_dir}}/history/erp_customers_*.csv'],
              all_varchar = true, filename = true, union_by_name = true);
