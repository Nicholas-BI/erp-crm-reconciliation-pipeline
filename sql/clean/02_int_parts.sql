CREATE OR REPLACE TABLE int_parts AS
SELECT DISTINCT
    upper(trim(part_num))         AS part_num,
    trim(description)             AS description,
    trim(prod_group)              AS prod_group,
    unit_cost::DECIMAL(12, 4)     AS unit_cost,
    list_price::DECIMAL(12, 4)    AS list_price,
    upper(trim(uom))              AS uom
FROM stg_erp_parts;
