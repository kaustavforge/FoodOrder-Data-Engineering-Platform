-- Validate report KPI totals against the Gold fact.
SELECT
    COUNT(DISTINCT order_id) AS total_orders,
    COUNT(DISTINCT CASE WHEN order_status = 'DELIVERED' THEN order_id END) AS delivered_orders,
    COUNT(DISTINCT CASE WHEN order_status = 'CANCELLED' THEN order_id END) AS cancelled_orders,
    SUM(CASE WHEN order_status = 'DELIVERED' THEN total_order_amount ELSE 0 END) AS delivered_order_value,
    AVG(CASE WHEN order_status = 'DELIVERED' THEN total_order_amount END) AS delivered_aov
FROM food_order.gold.fact_orders;

-- Fact grain: one row per order.
SELECT order_id, COUNT(*) AS row_count
FROM food_order.gold.fact_orders
GROUP BY order_id
HAVING COUNT(*) <> 1;

-- Type 2 customer history: exactly one current version per customer.
SELECT customer_id,
       SUM(CASE WHEN is_current THEN 1 ELSE 0 END) AS current_versions
FROM food_order.gold.dim_customers
GROUP BY customer_id
HAVING SUM(CASE WHEN is_current THEN 1 ELSE 0 END) <> 1;
