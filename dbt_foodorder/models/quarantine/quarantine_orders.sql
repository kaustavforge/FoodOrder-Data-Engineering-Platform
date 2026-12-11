SELECT
    *,
    CASE
        WHEN order_id IS NULL OR TRIM(CAST(order_id AS STRING)) = '' THEN 'MISSING_PRIMARY_KEY'
        WHEN updated_at IS NULL THEN 'MISSING_UPDATED_AT'
    END AS _quarantine_reason
FROM {{ ref('br_orders') }}
WHERE order_id IS NULL
   OR TRIM(CAST(order_id AS STRING)) = ''
   OR updated_at IS NULL
