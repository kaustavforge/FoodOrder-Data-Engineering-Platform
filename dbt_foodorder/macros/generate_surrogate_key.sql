{# {% macro generate_surrogate_key(field_list) %}
    {%- set fields = [] -%}
    {%- for field in field_list -%}
        {%- do fields.append("coalesce(cast(" ~ field ~ " as string), '__dbt_null__')") -%}
    {%- endfor -%}
    md5(concat_ws('||', {{ fields | join(', ') }}))
{% endmacro %} #}


{# Generate a deterministic hash for internal key lookup #}
{% macro surrogate_key_hash(field_list) %}
    sha2(
        to_json(
            named_struct(
                {% for field in field_list %}
                    '{{ field.split('.')[-1] }}',
                    coalesce(
                        cast({{ field }} as string),
                        '__dbt_null__'
                    ){% if not loop.last %},{% endif %}
                {% endfor %}
            )
        ),
        256
    )
{% endmacro %}


{# Synchronize registry using explicitly ordered integer keys #}
{% macro sync_surrogate_key_registry(
    source_relation,
    entity_name,
    field_list
) %}

    {% if execute %}

        {% set registry = 'food_order.gold.surrogate_key_registry' %}

        {% set candidates = 'food_order.gold._surrogate_key_registry_candidates' %}

        {% do run_query(
            'CREATE SCHEMA IF NOT EXISTS food_order.gold'
        ) %}

        {# Registry uses explicit BIGINT values, not IDENTITY #}
        {% set create_table_sql %}
            CREATE TABLE IF NOT EXISTS {{ registry }} (
                surrogate_key BIGINT NOT NULL,
                entity_name STRING NOT NULL,
                natural_key_hash STRING NOT NULL
            )
            USING DELTA
        {% endset %}

        {% do run_query(create_table_sql) %}

        {# Get the next available key for this entity #}
        {% set max_query %}
            SELECT COALESCE(MAX(surrogate_key), 0)
            FROM {{ registry }}
            WHERE entity_name = '{{ entity_name }}'
        {% endset %}

        {% set max_result = run_query(max_query) %}
        {% set current_max = max_result.columns[0].values()[0] | int %}

        {# Build natural-key sort columns #}
        {% set projected_fields = [] %}
        {% set sort_fields = [] %}

        {% for field in field_list %}
            {% do projected_fields.append(
                field ~ ' AS sort_key_' ~ loop.index0
            ) %}

            {% do sort_fields.append(
                'sort_key_' ~ loop.index0
            ) %}
        {% endfor %}

        {# Generate sorted keys for previously unseen records #}
        {% set create_candidates_sql %}

            CREATE OR REPLACE TABLE {{ candidates }}
            USING DELTA
            AS

            WITH source_keys AS (

                SELECT DISTINCT
                    {{ surrogate_key_hash(field_list) }} AS natural_key_hash,
                    {{ projected_fields | join(', ') }}

                FROM {{ source_relation }}

                WHERE
                    {% for field in field_list %}
                        {{ field }} IS NOT NULL
                        {% if not loop.last %} AND {% endif %}
                    {% endfor %}

            ),

            new_keys AS (

                SELECT source.*
                FROM source_keys source

                LEFT ANTI JOIN {{ registry }} existing

                    ON existing.entity_name = '{{ entity_name }}'
                   AND existing.natural_key_hash =
                       source.natural_key_hash

            )

            SELECT
                CAST(
                    {{ current_max }} +
                    ROW_NUMBER() OVER (
                        ORDER BY {{ sort_fields | join(', ') }}
                    )
                    AS BIGINT
                ) AS surrogate_key,

                '{{ entity_name }}' AS entity_name,

                natural_key_hash

            FROM new_keys

        {% endset %}

        {% do run_query(create_candidates_sql) %}

        {# Insert the explicitly assigned keys #}
        {% set insert_sql %}

            INSERT INTO {{ registry }} (
                surrogate_key,
                entity_name,
                natural_key_hash
            )

            SELECT
                surrogate_key,
                entity_name,
                natural_key_hash

            FROM {{ candidates }}

        {% endset %}

        {% do run_query(insert_sql) %}

        {% do run_query(
            'DROP TABLE IF EXISTS ' ~ candidates
        ) %}

        {% do log(
            'Sorted integer surrogate keys synchronized for '
            ~ entity_name,
            info=True
        ) %}

    {% endif %}

{% endmacro %}


{# Retrieve the persistent integer surrogate key #}
{% macro generate_surrogate_key(
    field_list,
    entity_name='customer'
) %}

    (
        SELECT MAX(registry.surrogate_key)

        FROM food_order.gold.surrogate_key_registry AS registry

        WHERE registry.entity_name = '{{ entity_name }}'

          AND registry.natural_key_hash =
              {{ surrogate_key_hash(field_list) }}
    )

{% endmacro %}
