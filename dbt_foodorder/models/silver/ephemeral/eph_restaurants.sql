WITH cleaned AS (
    SELECT
        NULLIF(TRIM(restaurant_id), '') AS restaurant_id,
        INITCAP(NULLIF(TRIM(restaurant_name), '')) AS restaurant_name,
        INITCAP(NULLIF(TRIM(cuisine_type), '')) AS cuisine_type,
        INITCAP(NULLIF(TRIM(city), '')) AS city,
        INITCAP(NULLIF(TRIM(state), '')) AS state,
        TRY_CAST(restaurant_rating AS DECIMAL(3,1)) AS restaurant_rating,
        TRY_CAST(is_active AS BOOLEAN) AS is_active,
        TRY_CAST(updated_at AS TIMESTAMP) AS updated_at
    FROM {{ ref('br_restaurants') }}
)

SELECT *
FROM cleaned
WHERE restaurant_id IS NOT NULL
  AND updated_at IS NOT NULL
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY restaurant_id
    ORDER BY updated_at DESC
) = 1
