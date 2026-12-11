
{{ config(materialized='table', file_format='delta') }}

SELECT
    -- Order information
    f.order_id,
    f.order_timestamp,
    f.order_status,
    f.quantity,
    f.unit_price,
    f.gross_item_amount,
    f.net_item_amount,
    f.discount_amount,
    f.tax_amount,
    f.delivery_fee,
    f.total_order_amount,
    f.delivery_duration_minutes,

    -- Customer information
    c.customer_id,
    c.first_name,
    c.last_name,
    c.city AS customer_city,

    -- Restaurant information
    r.restaurant_id,
    r.restaurant_name,
    r.cuisine_type,

    -- Food item information
    i.food_item_id,
    i.item_name,
    i.category,

    -- Calendar information
    d.year_number,
    d.month_number,
    d.month_name

FROM {{ ref('fact_orders') }} f

LEFT JOIN {{ ref('dim_customers') }} c
    ON f.customer_key = c.customer_key

LEFT JOIN {{ ref('dim_restaurants') }} r
    ON f.restaurant_key = r.restaurant_key

LEFT JOIN {{ ref('dim_food_items') }} i
    ON f.food_item_key = i.food_item_key

LEFT JOIN {{ ref('dim_date') }} d
    ON f.order_date_key = d.date_key
