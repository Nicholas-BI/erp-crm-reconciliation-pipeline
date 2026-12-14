CREATE OR REPLACE TABLE stg_crm_companies AS
SELECT * FROM read_csv('{{raw_dir}}/crm_companies.csv', all_varchar = true);
