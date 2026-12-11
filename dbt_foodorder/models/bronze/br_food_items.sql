SELECT
    food_item_id,
    restaurant_id,
    item_name,
    category,
    TRY_CAST(unit_price AS DECIMAL(12,2)) AS unit_price,
    TRY_CAST(is_vegetarian AS BOOLEAN) AS is_vegetarian,
    TRY_CAST(is_available AS BOOLEAN) AS is_available,
    TRY_CAST(updated_at AS TIMESTAMP) AS updated_at
FROM {{ source('raw_foodorder', 'food_items') }}
