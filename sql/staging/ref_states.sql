CREATE OR REPLACE TABLE ref_states AS
SELECT * FROM read_csv('{{ref_dir}}/us_states.csv', all_varchar = true);
