SELECT
    *,
    CASE
        WHEN food_item_id IS NULL OR TRIM(CAST(food_item_id AS STRING)) = '' THEN 'MISSING_PRIMARY_KEY'
        WHEN updated_at IS NULL THEN 'MISSING_UPDATED_AT'
    END AS _quarantine_reason
FROM {{ ref('br_food_items') }}
WHERE food_item_id IS NULL
   OR TRIM(CAST(food_item_id AS STRING)) = ''
   OR updated_at IS NULL
