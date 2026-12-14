-- Shared helpers used by every layer.

-- name_key: a matching key for company names. Lower-case, "&" -> "and",
-- punctuation stripped, legal suffixes dropped, spaces collapsed.
-- "SUMMIT TOOL & DIE, INC." and "Summit Tool and Die" both become "summit tool and die".
CREATE OR REPLACE MACRO name_key(s) AS
    trim(regexp_replace(
        regexp_replace(
            regexp_replace(lower(replace(coalesce(s, ''), '&', ' and ')), '[^a-z0-9 ]', ' ', 'g'),
            '\b(inc|llc|co|corp|corporation|company|ltd|the)\b', ' ', 'g'),
        '\s+', ' ', 'g'));

-- blank_to_null: CSV exports use empty strings and stray spaces for "no value".
CREATE OR REPLACE MACRO blank_to_null(s) AS nullif(trim(s), '');

-- parse_any_date: the ERP export mixes ISO and US-style dates.
CREATE OR REPLACE MACRO parse_any_date(s) AS coalesce(
    try_strptime(trim(s), '%Y-%m-%d'),
    try_strptime(trim(s), '%m/%d/%Y'))::DATE;
