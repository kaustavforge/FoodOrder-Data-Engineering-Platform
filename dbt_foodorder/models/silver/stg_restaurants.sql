{{ config(
    materialized='incremental',
    incremental_strategy='merge',
    unique_key='restaurant_id',
    file_format='delta'
) }}

SELECT *
FROM {{ ref('eph_restaurants') }}
WHERE restaurant_id IS NOT NULL
  AND updated_at IS NOT NULL
{% if is_incremental() %}
  AND updated_at >= (
      SELECT COALESCE(MAX(updated_at), TIMESTAMP('1900-01-01 00:00:00'))
      FROM {{ this }}
  )
{% endif %}
