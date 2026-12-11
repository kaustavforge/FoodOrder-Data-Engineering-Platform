WITH cleaned AS (
    SELECT
        NULLIF(TRIM(order_id), '') AS order_id,
        NULLIF(TRIM(customer_id), '') AS customer_id,
        NULLIF(TRIM(restaurant_id), '') AS restaurant_id,
        NULLIF(TRIM(food_item_id), '') AS food_item_id,
        TRY_CAST(order_timestamp AS TIMESTAMP) AS order_timestamp,
        TRY_CAST(quantity AS INT) AS quantity,
        TRY_CAST(unit_price AS DECIMAL(12,2)) AS unit_price,
        TRY_CAST(discount_amount AS DECIMAL(12,2)) AS discount_amount,
        TRY_CAST(tax_amount AS DECIMAL(12,2)) AS tax_amount,
        TRY_CAST(delivery_fee AS DECIMAL(12,2)) AS delivery_fee,
        UPPER(NULLIF(TRIM(payment_method), '')) AS payment_method,
        UPPER(NULLIF(TRIM(order_status), '')) AS order_status,
        TRY_CAST(delivery_timestamp AS TIMESTAMP) AS delivery_timestamp,
        TRY_CAST(customer_rating AS DECIMAL(2,1)) AS customer_rating,
        TRY_CAST(updated_at AS TIMESTAMP) AS updated_at
    FROM {{ ref('br_orders') }}
)

SELECT *
FROM cleaned
WHERE order_id IS NOT NULL
  AND updated_at IS NOT NULL
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY order_id
    ORDER BY updated_at DESC
) = 1
