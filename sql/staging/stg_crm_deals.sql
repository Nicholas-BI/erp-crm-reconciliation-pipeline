CREATE OR REPLACE TABLE stg_crm_deals AS
SELECT * FROM read_csv('{{raw_dir}}/crm_deals.csv', all_varchar = true);
