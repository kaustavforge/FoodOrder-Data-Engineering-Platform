{{ config(materialized='table', file_format='delta') }}

SELECT
    c.customer_id,
    c.customer_segment,
    c.city,
    c.state,
    COUNT(CASE WHEN f.order_status = 'DELIVERED' THEN 1 END) AS delivered_orders,
    SUM(CASE WHEN f.order_status = 'DELIVERED' THEN f.total_order_amount ELSE 0 END) AS observed_lifetime_value,
    AVG(CASE WHEN f.order_status = 'DELIVERED' THEN f.total_order_amount END) AS delivered_aov,
    MAX(CASE WHEN f.order_status = 'DELIVERED' THEN f.order_timestamp END) AS last_delivered_order_timestamp
FROM {{ ref('fact_orders') }} f
JOIN {{ ref('dim_customers') }} c
  ON f.customer_id = c.customer_id
 AND c.is_current = TRUE
GROUP BY c.customer_id, c.customer_segment, c.city, c.state
