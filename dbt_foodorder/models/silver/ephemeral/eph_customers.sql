WITH cleaned AS (
    SELECT
        NULLIF(TRIM(customer_id), '') AS customer_id,
        INITCAP(NULLIF(TRIM(first_name), '')) AS first_name,
        INITCAP(NULLIF(TRIM(last_name), '')) AS last_name,
        LOWER(NULLIF(TRIM(email), '')) AS email,
        NULLIF(REGEXP_REPLACE(phone, '[^0-9+]', ''), '') AS phone,
        INITCAP(NULLIF(TRIM(city), '')) AS city,
        INITCAP(NULLIF(TRIM(state), '')) AS state,
        UPPER(NULLIF(TRIM(customer_segment), '')) AS customer_segment,
        TRY_CAST(registration_date AS DATE) AS registration_date,
        TRY_CAST(updated_at AS TIMESTAMP) AS updated_at
    FROM {{ ref('br_customers') }}
)

SELECT *
FROM cleaned
WHERE customer_id IS NOT NULL
  AND updated_at IS NOT NULL
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY customer_id
    ORDER BY updated_at DESC
) = 1
