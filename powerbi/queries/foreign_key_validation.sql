-- Expected: zero rows. Check every fact foreign key against its Gold dimension.
-- CAST keys to STRING so the UNION has a consistent output type.

SELECT
    'customer_key' AS relationship_name,
    f.order_id,
    CAST(f.customer_key AS STRING) AS missing_key
FROM food_order.gold.fact_orders f
LEFT JOIN food_order.gold.dim_customers d
    ON f.customer_key = d.customer_key
WHERE d.customer_key IS NULL

UNION ALL

SELECT
    'restaurant_key' AS relationship_name,
    f.order_id,
    CAST(f.restaurant_key AS STRING) AS missing_key
FROM food_order.gold.fact_orders f
LEFT JOIN food_order.gold.dim_restaurants d
    ON f.restaurant_key = d.restaurant_key
WHERE d.restaurant_key IS NULL

UNION ALL

SELECT
    'food_item_key' AS relationship_name,
    f.order_id,
    CAST(f.food_item_key AS STRING) AS missing_key
FROM food_order.gold.fact_orders f
LEFT JOIN food_order.gold.dim_food_items d
    ON f.food_item_key = d.food_item_key
WHERE d.food_item_key IS NULL

UNION ALL

SELECT
    'order_date_key' AS relationship_name,
    f.order_id,
    CAST(f.order_date_key AS STRING) AS missing_key
FROM food_order.gold.fact_orders f
LEFT JOIN food_order.gold.dim_date d
    ON f.order_date_key = d.date_key
WHERE d.date_key IS NULL;
