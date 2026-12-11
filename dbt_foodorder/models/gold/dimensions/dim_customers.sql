
{{ config(materialized='table', file_format='delta') }}

WITH customer_versions AS (
    SELECT
        *,
        {{ generate_surrogate_key(
            ['customer_id', 'dbt_valid_from'],
            'customer'
        ) }} AS customer_key
    FROM {{ ref('snap_customers') }}
)

SELECT
    customer_key,
    customer_id,
    first_name,
    last_name,
    email,
    phone,
    city,
    state,
    customer_segment,
    registration_date,
    dbt_valid_from AS effective_from,
    COALESCE(
        dbt_valid_to,
        TIMESTAMP('9999-12-31 00:00:00')
    ) AS effective_to,
    CASE
        WHEN dbt_valid_to IS NULL THEN TRUE
        ELSE FALSE
    END AS is_current
FROM customer_versions
