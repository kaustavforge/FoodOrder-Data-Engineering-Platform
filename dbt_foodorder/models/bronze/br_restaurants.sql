SELECT
    restaurant_id,
    restaurant_name,
    cuisine_type,
    city,
    state,
    TRY_CAST(restaurant_rating AS DECIMAL(3,1)) AS restaurant_rating,
    TRY_CAST(is_active AS BOOLEAN) AS is_active,
    TRY_CAST(updated_at AS TIMESTAMP) AS updated_at
FROM {{ source('raw_foodorder', 'restaurants') }}
