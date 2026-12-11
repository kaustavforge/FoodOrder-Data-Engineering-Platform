SELECT
    *,
    CASE
        WHEN customer_id IS NULL OR TRIM(CAST(customer_id AS STRING)) = '' THEN 'MISSING_PRIMARY_KEY'
        WHEN updated_at IS NULL THEN 'MISSING_UPDATED_AT'
    END AS _quarantine_reason
FROM {{ ref('br_customers') }}
WHERE customer_id IS NULL
   OR TRIM(CAST(customer_id AS STRING)) = ''
   OR updated_at IS NULL
