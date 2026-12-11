-- Expected: zero rows. Critical fact identifiers and analytical fields should be populated.
SELECT 'order_id' AS column_name, COUNT(*) AS null_count
FROM food_order.gold.fact_orders
WHERE order_id IS NULL
HAVING COUNT(*) > 0

UNION ALL
SELECT 'order_timestamp', COUNT(*)
FROM food_order.gold.fact_orders
WHERE order_timestamp IS NULL
HAVING COUNT(*) > 0

UNION ALL
SELECT 'order_status', COUNT(*)
FROM food_order.gold.fact_orders
WHERE order_status IS NULL
HAVING COUNT(*) > 0

UNION ALL
SELECT 'customer_key', COUNT(*)
FROM food_order.gold.fact_orders
WHERE customer_key IS NULL
HAVING COUNT(*) > 0

UNION ALL
SELECT 'restaurant_key', COUNT(*)
FROM food_order.gold.fact_orders
WHERE restaurant_key IS NULL
HAVING COUNT(*) > 0

UNION ALL
SELECT 'food_item_key', COUNT(*)
FROM food_order.gold.fact_orders
WHERE food_item_key IS NULL
HAVING COUNT(*) > 0

UNION ALL
SELECT 'order_date_key', COUNT(*)
FROM food_order.gold.fact_orders
WHERE order_date_key IS NULL
HAVING COUNT(*) > 0;
