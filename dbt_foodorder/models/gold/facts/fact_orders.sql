
{# Define dimension relationships once #}
{% set dimensions = [
    {
        'alias': 'c',
        'relation': 'dim_customers',
        'surrogate_key': 'customer_key',
        'fact_key': 'customer_id',
        'dimension_key': 'customer_id',
        'effective_dating': true
    },
    {
        'alias': 'r',
        'relation': 'dim_restaurants',
        'surrogate_key': 'restaurant_key',
        'fact_key': 'restaurant_id',
        'dimension_key': 'restaurant_id',
        'effective_dating': false
    },
    {
        'alias': 'f',
        'relation': 'dim_food_items',
        'surrogate_key': 'food_item_key',
        'fact_key': 'food_item_id',
        'dimension_key': 'food_item_id',
        'effective_dating': false
    }
] %}


{{ config(
    materialized='incremental',
    incremental_strategy='merge',
    unique_key='order_id',
    file_format='delta'
) }}

WITH orders AS (

    SELECT *
    FROM {{ ref('stg_orders') }}

    {% if is_incremental() %}
    WHERE updated_at >= (
        SELECT COALESCE(
            MAX(updated_at),
            TIMESTAMP('1900-01-01 00:00:00')
        ) - INTERVAL 7 DAYS
        FROM {{ this }}
    )
    {% endif %}

),

joined AS (

    SELECT
        o.*,

        {# Generate dimension surrogate key columns #}
        {% for dimension in dimensions %}
        {{ dimension.alias }}.{{ dimension.surrogate_key }}
            AS {{ dimension.surrogate_key }},
        {% endfor %}

        CAST(
            DATE_FORMAT(o.order_timestamp, 'yyyyMMdd')
            AS INT
        ) AS order_date_key,

        o.quantity * o.unit_price AS gross_item_amount,

        o.quantity * o.unit_price
            - o.discount_amount AS net_item_amount,

        o.quantity * o.unit_price
            - o.discount_amount
            + o.tax_amount
            + o.delivery_fee AS total_order_amount,

        CASE
            WHEN o.delivery_timestamp IS NOT NULL
            THEN (
                UNIX_TIMESTAMP(o.delivery_timestamp)
                - UNIX_TIMESTAMP(o.order_timestamp)
            ) / 60.0
            ELSE NULL
        END AS delivery_duration_minutes

    FROM orders o

    {# Generate dimension joins #}
    {% for dimension in dimensions %}

    LEFT JOIN {{ ref(dimension.relation) }} AS {{ dimension.alias }}

        ON o.{{ dimension.fact_key }}
         = {{ dimension.alias }}.{{ dimension.dimension_key }}

        {% if dimension.effective_dating %}
        AND o.order_timestamp >= {{ dimension.alias }}.effective_from
        AND o.order_timestamp < {{ dimension.alias }}.effective_to
        {% endif %}

    {% endfor %}

)

SELECT
    {{ generate_surrogate_key(
        ['order_id'],
        'order'
    ) }} AS order_key,

    *

FROM joined
