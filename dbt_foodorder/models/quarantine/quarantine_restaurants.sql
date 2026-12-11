SELECT
    *,
    CASE
        WHEN restaurant_id IS NULL OR TRIM(CAST(restaurant_id AS STRING)) = '' THEN 'MISSING_PRIMARY_KEY'
        WHEN updated_at IS NULL THEN 'MISSING_UPDATED_AT'
    END AS _quarantine_reason
FROM {{ ref('br_restaurants') }}
WHERE restaurant_id IS NULL
   OR TRIM(CAST(restaurant_id AS STRING)) = ''
   OR updated_at IS NULL
