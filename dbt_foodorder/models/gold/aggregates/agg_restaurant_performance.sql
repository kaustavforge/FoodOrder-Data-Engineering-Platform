{{ config(materialized='table', file_format='delta') }}

SELECT
    r.restaurant_key,
    r.restaurant_id,
    r.restaurant_name,
    r.cuisine_type,
    COUNT(*) AS total_orders,
    SUM(CASE WHEN f.order_status = 'DELIVERED' THEN 1 ELSE 0 END) AS delivered_orders,
    SUM(CASE WHEN f.order_status = 'CANCELLED' THEN 1 ELSE 0 END) AS cancelled_orders,
    SUM(CASE WHEN f.order_status = 'DELIVERED' THEN f.total_order_amount ELSE 0 END) AS delivered_order_value,
    AVG(CASE WHEN f.order_status = 'DELIVERED' THEN f.delivery_duration_minutes END) AS avg_delivery_minutes,
    AVG(CASE WHEN f.order_status = 'DELIVERED' THEN f.customer_rating END) AS avg_customer_rating
FROM {{ ref('fact_orders') }} f
JOIN {{ ref('dim_restaurants') }} r
  ON f.restaurant_key = r.restaurant_key
GROUP BY r.restaurant_key, r.restaurant_id, r.restaurant_name, r.cuisine_type
