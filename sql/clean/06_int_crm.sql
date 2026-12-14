CREATE OR REPLACE TABLE int_crm_owners AS
SELECT owner_id::BIGINT AS owner_id, trim(first_name) || ' ' || trim(last_name) AS owner_name,
       lower(trim(email)) AS email, upper(blank_to_null(erp_rep_code)) AS erp_rep_code,
       active::BOOLEAN AS active
FROM stg_crm_owners;

-- State arrives as 'OH', 'Ohio' or 'oh '. Map everything to the two-letter code.
CREATE OR REPLACE TABLE int_crm_companies AS
SELECT
    c.company_id::BIGINT                        AS company_id,
    trim(c.name)                                AS name,
    name_key(c.name)                            AS name_key,
    blank_to_null(c.domain)                     AS domain,
    trim(c.city)                                AS city,
    s.state_code                                AS state,
    trim(c.state)                               AS state_raw,
    upper(blank_to_null(c.erp_customer_id))     AS erp_customer_id,
    c.owner_id::BIGINT                          AS owner_id,
    trim(c.lifecycle_stage)                     AS lifecycle_stage,
    c.created_at::TIMESTAMP                     AS created_at
FROM stg_crm_companies c
LEFT JOIN ref_states s
       ON upper(trim(c.state)) = s.state_code
       OR lower(trim(c.state)) = lower(s.state_name);

-- CRM timestamps are UTC; the business runs on Eastern time.
CREATE OR REPLACE TABLE int_crm_deals AS
SELECT
    deal_id::BIGINT                             AS deal_id,
    company_id::BIGINT                          AS company_id,
    trim(deal_name)                             AS deal_name,
    amount::DECIMAL(14, 2)                      AS amount,
    trim(stage)                                 AS stage,
    timezone('America/New_York', (close_date::TIMESTAMP) AT TIME ZONE 'UTC')::DATE AS close_date,
    owner_id::BIGINT                            AS owner_id,
    blank_to_null(erp_order_ref)                AS erp_order_ref_raw,
    -- 'SO-104233', '104233.0' and ' 104233' are all order 104233
    try_cast(nullif(regexp_extract(erp_order_ref, '(\d{5,})', 1), '') AS INTEGER) AS erp_order_num
FROM stg_crm_deals;
