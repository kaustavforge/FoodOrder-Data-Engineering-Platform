{{ config(materialized='table', file_format='delta') }}

SELECT
    order_date_key,
    COUNT(*) AS total_orders,
    SUM(CASE WHEN order_status = 'DELIVERED' THEN 1 ELSE 0 END) AS delivered_orders,
    SUM(CASE WHEN order_status = 'CANCELLED' THEN 1 ELSE 0 END) AS cancelled_orders,
    SUM(CASE WHEN order_status = 'DELIVERED' THEN total_order_amount ELSE 0 END) AS delivered_order_value,
    AVG(CASE WHEN order_status = 'DELIVERED' THEN total_order_amount END) AS delivered_aov
FROM {{ ref('fact_orders') }}
GROUP BY order_date_key
