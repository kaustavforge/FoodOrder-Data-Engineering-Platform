{{ config(materialized='table', file_format='delta') }}

SELECT
    i.food_item_key,
    i.food_item_id,
    i.item_name,
    i.category,
    SUM(CASE WHEN f.order_status = 'DELIVERED' THEN f.quantity ELSE 0 END) AS delivered_quantity,
    SUM(CASE WHEN f.order_status = 'DELIVERED' THEN f.total_order_amount ELSE 0 END) AS delivered_order_value,
    COUNT(CASE WHEN f.order_status = 'DELIVERED' THEN 1 END) AS delivered_order_count
FROM {{ ref('fact_orders') }} f
JOIN {{ ref('dim_food_items') }} i
  ON f.food_item_key = i.food_item_key
GROUP BY i.food_item_key, i.food_item_id, i.item_name, i.category
