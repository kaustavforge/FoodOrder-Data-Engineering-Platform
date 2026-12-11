
{{ config(materialized='table', file_format='delta') }}

SELECT
    {{ generate_surrogate_key(
        ['food_item_id'],
        'food_item'
    ) }} AS food_item_key,
    *
FROM {{ ref('stg_food_items') }}
