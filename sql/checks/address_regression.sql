-- name: address_regression
-- severity: warn
-- description: Customers whose address was present in an earlier snapshot but blank in the latest extract.
SELECT cust_id AS entity_key, 'recovered from ' || address_recovered_from || ' snapshot' AS detail
FROM int_customers WHERE address_recovered
