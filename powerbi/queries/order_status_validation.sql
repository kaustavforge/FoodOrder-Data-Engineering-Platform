-- Expected: zero rows. Keep this list aligned with the accepted statuses in dbt.
SELECT
    order_status,
    COUNT(*) AS row_count
FROM food_order.gold.fact_orders
WHERE order_status NOT IN ('DELIVERED', 'CANCELLED', 'PENDING')
   OR order_status IS NULL
GROUP BY order_status;
