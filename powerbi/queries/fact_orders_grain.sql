-- Expected: zero rows. fact_orders is designed for one row per order_id.
SELECT
    order_id,
    COUNT(*) AS row_count
FROM food_order.gold.fact_orders
GROUP BY order_id
HAVING COUNT(*) <> 1;
