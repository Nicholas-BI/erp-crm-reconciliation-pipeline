-- Current customer list, typed and cleaned.
-- If the newest extract has a blank address but an earlier snapshot had one,
-- keep the last known address and flag the row, so the loss is visible and recoverable.
CREATE OR REPLACE TABLE int_customer_snapshots AS
SELECT
    cust_num::INTEGER                     AS cust_num,
    upper(trim(cust_id))                  AS cust_id,
    trim(name)                            AS name,
    name_key(name)                        AS name_key,
    blank_to_null(address1)               AS address1,
    blank_to_null(city)                   AS city,
    upper(trim(state))                    AS state,
    blank_to_null(zip)                    AS zip,
    upper(trim(rep_code))                 AS rep_code,
    trim(terms_code)                      AS terms_code,
    parse_any_date(created_date)          AS created_date,
    snapshot_date
FROM stg_erp_customer_snapshots;

CREATE OR REPLACE TABLE int_customers AS
WITH latest AS (
    SELECT * FROM int_customer_snapshots
    WHERE snapshot_date = (SELECT max(snapshot_date) FROM int_customer_snapshots)
),
last_good AS (   -- most recent earlier snapshot that still had an address
    SELECT cust_num, address1, city, zip, snapshot_date
    FROM int_customer_snapshots
    WHERE address1 IS NOT NULL
    QUALIFY row_number() OVER (PARTITION BY cust_num ORDER BY snapshot_date DESC) = 1
)
SELECT
    l.cust_num, l.cust_id, l.name, l.name_key,
    coalesce(l.address1, g.address1) AS address1,
    coalesce(l.city, g.city)         AS city,
    l.state,
    coalesce(l.zip, g.zip)           AS zip,
    l.rep_code, l.terms_code, l.created_date,
    (l.address1 IS NULL AND g.address1 IS NOT NULL) AS address_recovered,
    CASE WHEN l.address1 IS NULL THEN g.snapshot_date END AS address_recovered_from,
    l.snapshot_date
FROM latest l
LEFT JOIN last_good g USING (cust_num);
