
{{ config(materialized='table', file_format='delta') }}

SELECT
    {{ generate_surrogate_key(
        ['restaurant_id'],
        'restaurant'
    ) }} AS restaurant_key,
    *
FROM {{ ref('stg_restaurants') }}
