WITH cleaned AS (
    SELECT
        NULLIF(TRIM(food_item_id), '') AS food_item_id,
        NULLIF(TRIM(restaurant_id), '') AS restaurant_id,
        INITCAP(NULLIF(TRIM(item_name), '')) AS item_name,
        INITCAP(NULLIF(TRIM(category), '')) AS category,
        TRY_CAST(unit_price AS DECIMAL(12,2)) AS unit_price,
        TRY_CAST(is_vegetarian AS BOOLEAN) AS is_vegetarian,
        TRY_CAST(is_available AS BOOLEAN) AS is_available,
        TRY_CAST(updated_at AS TIMESTAMP) AS updated_at
    FROM {{ ref('br_food_items') }}
)

SELECT *
FROM cleaned
WHERE food_item_id IS NOT NULL
  AND updated_at IS NOT NULL
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY food_item_id
    ORDER BY updated_at DESC
) = 1
