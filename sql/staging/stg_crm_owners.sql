CREATE OR REPLACE TABLE stg_crm_owners AS
SELECT * FROM read_csv('{{raw_dir}}/crm_owners.csv', all_varchar = true);
