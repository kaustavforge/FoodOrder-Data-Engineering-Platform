SELECT
    order_id,
    customer_id,
    restaurant_id,
    food_item_id,
    TRY_CAST(order_timestamp AS TIMESTAMP) AS order_timestamp,
    TRY_CAST(quantity AS INT) AS quantity,
    TRY_CAST(unit_price AS DECIMAL(12,2)) AS unit_price,
    TRY_CAST(discount_amount AS DECIMAL(12,2)) AS discount_amount,
    TRY_CAST(tax_amount AS DECIMAL(12,2)) AS tax_amount,
    TRY_CAST(delivery_fee AS DECIMAL(12,2)) AS delivery_fee,
    payment_method,
    order_status,
    TRY_CAST(delivery_timestamp AS TIMESTAMP) AS delivery_timestamp,
    TRY_CAST(customer_rating AS DECIMAL(2,1)) AS customer_rating,
    TRY_CAST(updated_at AS TIMESTAMP) AS updated_at
FROM {{ source('raw_foodorder', 'orders') }}
