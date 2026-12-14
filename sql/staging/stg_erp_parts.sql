CREATE OR REPLACE TABLE stg_erp_parts AS
SELECT PartNum AS part_num, PartDescription AS description, ProdGroup AS prod_group,
       UnitCost AS unit_cost, ListPrice AS list_price, IUM AS uom
FROM read_csv('{{raw_dir}}/erp_parts.csv', all_varchar = true);
