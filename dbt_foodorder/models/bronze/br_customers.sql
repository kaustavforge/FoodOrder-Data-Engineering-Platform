SELECT
    customer_id,
    first_name,
    last_name,
    email,
    phone,
    city,
    state,
    customer_segment,
    TRY_CAST(registration_date AS DATE) AS registration_date,
    TRY_CAST(updated_at AS TIMESTAMP) AS updated_at
FROM {{ source('raw_foodorder', 'customers') }}
