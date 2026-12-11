
{% macro sync_all_surrogate_key_registries() %}

    {{ log(
        'Starting all surrogate key registry synchronizations...',
        info=True
    ) }}

    {# 1. Customer SCD Type 2 versions #}
    {% do sync_surrogate_key_registry(
        source_relation='food_order.silver.snap_customers',
        entity_name='customer',
        field_list=['customer_id', 'dbt_valid_from']
    ) %}

    {# 2. Restaurants #}
    {% do sync_surrogate_key_registry(
        source_relation='food_order.silver.stg_restaurants',
        entity_name='restaurant',
        field_list=['restaurant_id']
    ) %}

    {# 3. Food items #}
    {% do sync_surrogate_key_registry(
        source_relation='food_order.silver.stg_food_items',
        entity_name='food_item',
        field_list=['food_item_id']
    ) %}

    {# 4. Orders #}
    {% do sync_surrogate_key_registry(
        source_relation='food_order.silver.stg_orders',
        entity_name='order',
        field_list=['order_id']
    ) %}

    {{ log(
        'All four surrogate key registries synchronized successfully!',
        info=True
    ) }}

{% endmacro %}
