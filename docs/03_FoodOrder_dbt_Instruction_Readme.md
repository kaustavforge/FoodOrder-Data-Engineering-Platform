# FoodOrder Data Engineering Platform --- dbt End-to-End Guide

This guide records the project structure, layer-by-layer workflow,
commands, properties, macros, snapshots, Gold models, and tests
discussed for the FoodOrder project.

## Project assumptions

-   Run commands from `dbt_foodorder/`.
-   dbt Core uses the `dbt-databricks` adapter and Databricks as the
    target.
-   Neon PostgreSQL is ingested into Databricks Raw through the Lakeflow
    Connect UI.
-   The source cursor is `updated_at`; the entity primary key is the
    key.
-   Cursor-based ingestion is not automatically full CDC. A
    current-state/SCD Type 1 destination can retain only the latest row
    per key.
-   dbt models create Databricks relations when executed. A SQL preview
    does not itself materialize a model.

------------------------------------------------------------------------

## 1. Project structure

``` text
Food_Order_Project/
├── databricks/
│   └── ...                         # Databricks setup and ingestion
├── dbt_foodorder/
│   ├── analyses/
│   ├── macros/
│   │   ├── generate_schema_name.sql
│   │   ├── generate_surrogate_key.sql
│   │   └── sync_all_surrogate_key_registries.sql
│   ├── models/
│   │   ├── sources/
│   │   │   └── sources.yml
│   │   ├── bronze/
│   │   │   ├── br_customers.sql
│   │   │   ├── br_restaurants.sql
│   │   │   ├── br_food_items.sql
│   │   │   ├── br_orders.sql
│   │   │   └── properties.yml
│   │   ├── quarantine/
│   │   │   ├── quarantine_customers.sql
│   │   │   ├── quarantine_restaurants.sql
│   │   │   ├── quarantine_food_items.sql
│   │   │   ├── quarantine_orders.sql
│   │   │   └── properties.yml
│   │   ├── silver/
│   │   │   ├── ephemeral/
│   │   │   │   ├── eph_customers.sql
│   │   │   │   ├── eph_restaurants.sql
│   │   │   │   ├── eph_food_items.sql
│   │   │   │   └── eph_orders.sql
│   │   │   ├── stg_customers.sql
│   │   │   ├── stg_restaurants.sql
│   │   │   ├── stg_food_items.sql
│   │   │   ├── stg_orders.sql
│   │   │   └── properties.yml
│   │   └── gold/
│   │       ├── dimensions/
│   │       │   ├── dim_customers.sql
│   │       │   ├── dim_restaurants.sql
│   │       │   ├── dim_food_items.sql
│   │       │   └── dim_date.sql
│   │       ├── facts/
│   │       │   └── fact_orders.sql
│   │       ├── obt/
│   │       │   └── obt_order_analytics.sql
│   │       ├── aggregates/
│   │       │   ├── agg_daily_sales.sql
│   │       │   ├── agg_restaurant_performance.sql
│   │       │   ├── agg_customer_behavior.sql
│   │       │   └── agg_food_item_performance.sql
│   │       └── properties.yml
│   ├── snapshots/
│   │   └── dim_customers.yml
│   ├── tests/
│   │   ├── .gitkeep
│   │   └── dim_date_row_count.sql
│   ├── seeds/
│   └── dbt_project.yml
├── pyproject.toml
└── README.md
```

`profiles.yml` is commonly kept in the user's dbt configuration
directory rather than inside the project. Do not create a second profile
unless your setup explicitly uses one. In this project, keep the
`surrogate_key_hash` helper alongside the other surrogate-key macros in
`generate_surrogate_key.sql`; do not create a duplicate helper definition.

### Databricks catalog and schema layout

The target catalog is `food_order`. The schema naming macro controls the
schema component (`bronze`, `quarantine`, `silver`, or `gold`). The catalog
still comes from the configured Databricks target/profile.

<div style="border:1px solid #64748b;border-radius:14px;padding:18px 22px;background:#0f172a;color:#e2e8f0;margin:16px 0;">
  <div style="font-family:Segoe UI,Arial,sans-serif;font-size:18px;font-weight:700;color:#f8fafc;margin-bottom:12px;">Databricks Unity Catalog layout</div>
  <pre style="font-family:Consolas,Monaco,monospace;font-size:14px;line-height:1.75;white-space:pre-wrap;color:#e2e8f0;margin:0;">◉ food_order
│
├── 📁 raw_foodorder  <span style="color:#86efac;">← Lakeflow Connect destination</span>
│   ├── ▦ customers
│   ├── ▦ restaurants
│   ├── ▦ food_items
│   └── ▦ orders
│
├── 📁 bronze  <span style="color:#93c5fd;">← dbt Bronze models</span>
│   ├── ▦ br_customers
│   ├── ▦ br_restaurants
│   ├── ▦ br_food_items
│   └── ▦ br_orders
│
├── 📁 quarantine  <span style="color:#fcd34d;">← rejected records</span>
│   ├── ▦ quarantine_customers
│   ├── ▦ quarantine_restaurants
│   ├── ▦ quarantine_food_items
│   └── ▦ quarantine_orders
│
├── 📁 silver  <span style="color:#93c5fd;">← dbt Silver models</span>
│   ├── ▦ stg_customers
│   ├── ▦ stg_restaurants
│   ├── ▦ stg_food_items
│   ├── ▦ stg_orders
│   └── ◴ snap_customers  <span style="color:#86efac;">🟢 SCD TYPE 2 HISTORY</span>
│
└── 📁 gold  <span style="color:#93c5fd;">← dbt Gold models and key registry</span>
    ├── 📁 dimensions
    │   ├── ▦ dim_customers
    │   ├── ▦ dim_restaurants
    │   ├── ▦ dim_food_items
    │   └── ▦ dim_date
    ├── 📁 facts
    │   └── ▦ fact_orders
    ├── 📁 obt
    │   └── ▦ obt_order_analytics
    ├── 📁 aggregates
    │   ├── ▦ agg_daily_sales
    │   ├── ▦ agg_restaurant_performance
    │   ├── ▦ agg_customer_behavior
    │   └── ▦ agg_food_item_performance
    └── ▦ surrogate_key_registry  <span style="color:#fcd34d;">← persistent BIGINT key mappings</span></pre>
  <div style="font-family:Segoe UI,Arial,sans-serif;font-size:12px;color:#94a3b8;margin-top:12px;">Note: dimension/fact subfolders are dbt project folders. Databricks schemas are the catalog namespaces shown above; they are not necessarily separate Databricks folders.</div>
</div>

### Why `generate_schema_name.sql` is needed

By default, dbt can combine the target schema with a custom schema name
(for example, a development target schema plus `gold`). This project wants
the exact Databricks schemas `bronze`, `quarantine`, `silver`, and `gold`
inside the `food_order` catalog.

Create this file:

`macros/generate_schema_name.sql`

```sql
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- set default_schema = target.schema -%}

    {%- if custom_schema_name is none -%}
        {{ default_schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
```

This macro means:
- If a model has no custom schema configured, use `target.schema` from the active profile.
- If a model has `schema: bronze`, `schema: quarantine`, `schema: silver`, or `schema: gold`, use that exact schema name.
- It intentionally avoids dbt's usual target-schema prefix for custom schemas.

The macro does **not** choose the catalog. The catalog (`food_order`) comes from the Databricks target/profile or model catalog configuration. It also does not create the model relation itself; dbt creates the relation when the model is materialized.

### Configure schemas in `dbt_project.yml`

Under the existing `models:` section, map the project folders to their exact schemas. Replace `<project_name>` with the value of the top-level `name:` property in your `dbt_project.yml`:

```yaml
models:
  <project_name>:
    bronze:
      +schema: bronze
    quarantine:
      +schema: quarantine
    silver:
      +schema: silver
    gold:
      +schema: gold
```

Do not paste `<project_name>` literally. Use your actual dbt project name. Preserve your other existing `dbt_project.yml` settings.

The nested `silver/ephemeral/` models are ephemeral and do not create physical tables. The `snap_customers` snapshot is configured separately in its snapshot YAML with `schema: silver`.


### Model purpose and materialization

  -----------------------------------------------------------------------
  Model                   Purpose                 Typical materialization
  ----------------------- ----------------------- -----------------------
  Raw                     Lakeflow Connect        Created by ingestion
                          landing/current-state   
                          data                    

  Bronze                  Source-aligned data     View or Delta table,
                                                  per project config

  Quarantine              Invalid rows with       Table
                          rejection reason        

  `eph_*`                 Reusable Silver         Ephemeral; not a
                          transformation SQL      physical table

  `stg_*`                 Current-state Silver    Incremental Delta MERGE
                          records                 

  `snap_customers`        Observed customer       dbt snapshot relation
                          versions                

  `dim_customers`         Customer SCD Type 2     Table
                          dimension               

  `dim_restaurants`       Restaurant Type 1       Table
                          dimension               

  `dim_food_items`        Food item Type 1        Table
                          dimension               

  `dim_date`              Generated calendar      Table
                          dimension               

  `fact_orders`           Order transaction fact  Incremental Delta MERGE

  OBT                     Wide order analytics    Table
                          table                   

  Aggregates              Business summaries      Table or incremental,
                                                  per model
  -----------------------------------------------------------------------

There is no `dim_orders` in this design. Orders are represented by
`fact_orders`.

------------------------------------------------------------------------

## 2. Open the correct terminal and validate dbt

From PowerShell:

``` powershell
cd D:\Data-Engineering-Projects\Food_Order_Project\dbt_foodorder
```

If `.venv` is in the parent project folder:

``` powershell
..\.venv\Scripts\Activate.ps1
```

If `.venv` is inside `dbt_foodorder`:

``` powershell
.venv\Scripts\Activate.ps1
```

Then:

``` powershell
dbt --version
dbt debug
dbt parse
```

Run all commands from `dbt_foodorder/`, unless a command is explicitly
shown otherwise.

------------------------------------------------------------------------

## 3. Neon → Raw → Bronze → Silver: understand the update behavior

Lakeflow Connect uses the source primary key and `updated_at` cursor in
this design. Confirm the connector's actual destination mode.
Cursor-based ingestion alone does not mean that every source change is
retained as CDC history.

Example when the destination is current-state/SCD Type 1:

  -----------------------------------------------------------------------
  Day               Neon value        Pipeline run?     Current-state Raw
                                                        after next
                                                        successful
                                                        ingestion
  ----------------- ----------------- ----------------- -----------------
  Day 1             Delhi             Yes               Delhi

  Day 2             Kolkata           No                No ingestion on
                                                        Day 2

  Day 3             Mumbai            Yes               Mumbai
  -----------------------------------------------------------------------

If Kolkata was overwritten in Neon before the next ingestion and the
connector only writes current state, Raw may receive Mumbai without ever
retaining Kolkata.

### What the dbt snapshot sees

A dbt snapshot compares the current relation it reads with the prior
snapshot state.

-   If the prior snapshot recorded Delhi and the next snapshot sees
    Mumbai, it can close Delhi and insert Mumbai.
-   It cannot reconstruct Kolkata if Kolkata was overwritten before it
    reached the relation being snapshotted.
-   If three different customer IDs each change once, the next snapshot
    can capture all three latest rows.
-   If the same customer changes several times between snapshot runs,
    only the state visible at snapshot execution can be captured.

To preserve every intermediate update, the ingestion must retain
append-only change history or actual CDC events. A current-state cursor
feed plus a snapshot cannot guarantee every intermediate change.

------------------------------------------------------------------------

## 4. Bronze and quarantine

First verify that Lakeflow Connect has completed the Raw ingestion and
that `models/sources/sources.yml` points to the real Databricks source
relations.

List and build Bronze:

``` powershell
dbt ls --select "path:models/bronze"
dbt run --select "path:models/bronze"
dbt test --select "path:models/bronze"
```

Build and test quarantine:

``` powershell
dbt ls --select "path:models/quarantine"
dbt run --select "path:models/quarantine"
dbt test --select "path:models/quarantine"
```

### Bronze properties.yml pattern

Use actual model/column names from your SQL files. The following assumes
Bronze is current-state with one row per business key:

``` yaml
version: 2

models:
  - name: br_customers
    description: Source-aligned Bronze customer records.
    columns:
      - name: customer_id
        description: Source customer business key.
        data_tests:
          - not_null
          - unique
      - name: updated_at
        description: Source update timestamp.
        data_tests:
          - not_null

  - name: br_restaurants
    description: Source-aligned Bronze restaurant records.
    columns:
      - name: restaurant_id
        description: Source restaurant business key.
        data_tests:
          - not_null
          - unique
      - name: updated_at
        description: Source update timestamp.
        data_tests:
          - not_null

  - name: br_food_items
    description: Source-aligned Bronze food item records.
    columns:
      - name: food_item_id
        description: Source food item business key.
        data_tests:
          - not_null
          - unique
      - name: updated_at
        description: Source update timestamp.
        data_tests:
          - not_null

  - name: br_orders
    description: Source-aligned Bronze order records.
    columns:
      - name: order_id
        description: Source order business key.
        data_tests:
          - not_null
          - unique
      - name: updated_at
        description: Source update timestamp.
        data_tests:
          - not_null
```

If Bronze intentionally contains multiple versions per key, do not apply
`unique` to the business key. Test the actual grain instead.

------------------------------------------------------------------------

## 5. Ephemeral Silver models and ROW_NUMBER()

The four ephemeral files are reusable transformations, not physical
Databricks tables:

  File                    Deduplication key
  ----------------------- -------------------
  `eph_customers.sql`     `customer_id`
  `eph_restaurants.sql`   `restaurant_id`
  `eph_food_items.sql`    `food_item_id`
  `eph_orders.sql`        `order_id`

Example pattern:

``` sql
SELECT
    NULLIF(TRIM(customer_id), '') AS customer_id,
    INITCAP(NULLIF(TRIM(first_name), '')) AS first_name,
    INITCAP(NULLIF(TRIM(last_name), '')) AS last_name,
    LOWER(NULLIF(TRIM(email), '')) AS email,
    NULLIF(REGEXP_REPLACE(phone, '[^0-9+]', ''), '') AS phone,
    INITCAP(NULLIF(TRIM(city), '')) AS city,
    INITCAP(NULLIF(TRIM(state), '')) AS state,
    UPPER(NULLIF(TRIM(customer_segment), '')) AS customer_segment,
    TRY_CAST(registration_date AS DATE) AS registration_date,
    TRY_CAST(updated_at AS TIMESTAMP) AS updated_at
FROM {{ ref('br_customers') }}
WHERE NULLIF(TRIM(customer_id), '') IS NOT NULL
  AND TRY_CAST(updated_at AS TIMESTAMP) IS NOT NULL
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY NULLIF(TRIM(customer_id), '')
    ORDER BY TRY_CAST(updated_at AS TIMESTAMP) DESC
) = 1
```

Use the corresponding primary key for the other entities.
`NULLIF(TRIM(...), '')` turns blank strings into NULL; the `WHERE`
clause filters them. This is separate from downstream `not_null` tests:
the SQL cleans/filters rows, while tests validate the resulting model.

**ROW_NUMBER() limitation:** it keeps only the latest row per key. It
protects Silver MERGE from multiple source matches, but it discards
intermediate versions. If timestamps can tie, add a deterministic
tie-breaker such as a source sequence or ingestion timestamp. If
Raw/Bronze already contains only one current row per key, this
deduplication may be redundant.

No Jinja loop is needed in these four files. Plain SQL plus
`{{ ref() }}` is sufficient.

------------------------------------------------------------------------

## 6. Silver staging models

The four persistent Silver models are:

-   `stg_customers`
-   `stg_restaurants`
-   `stg_food_items`
-   `stg_orders`

They use incremental Delta MERGE with the entity primary key as
`unique_key`.

Example customer pattern:

``` sql
{{ config(
    materialized='incremental',
    incremental_strategy='merge',
    unique_key='customer_id',
    file_format='delta'
) }}

SELECT *
FROM {{ ref('eph_customers') }}

{% if is_incremental() %}
WHERE updated_at >= (
    SELECT COALESCE(
        MAX(updated_at),
        TIMESTAMP('1900-01-01 00:00:00')
    )
    FROM {{ this }}
)
{% endif %}
```

Use the matching unique key and ephemeral model for each entity.

The current project filter uses `MAX(updated_at)` without a seven-day
lookback. A seven-day lookback can be used if deliberately chosen, but
it does not guarantee capture of arbitrarily late/backdated data. The
`>=` condition reprocesses timestamp ties; the ephemeral model should
still deduplicate source matches before MERGE.

### Silver properties.yml

``` yaml
version: 2

models:
  - name: stg_customers
    description: >
      Incremental current-state customer table. Historical customer
      versions are stored in the dbt snapshot.
    columns:
      - name: customer_id
        description: Customer business key.
        data_tests:
          - not_null
          - unique
      - name: updated_at
        description: Latest source update timestamp.
        data_tests:
          - not_null
      - name: email
        description: Normalized customer email address.
        data_tests:
          - not_null

  - name: stg_restaurants
    description: Incremental current-state restaurant staging table using Type 1 behavior.
    columns:
      - name: restaurant_id
        description: Restaurant business key.
        data_tests:
          - not_null
          - unique
      - name: updated_at
        description: Latest source update timestamp.
        data_tests:
          - not_null

  - name: stg_food_items
    description: Incremental current-state food item staging table using Type 1 behavior.
    columns:
      - name: food_item_id
        description: Food item business key.
        data_tests:
          - not_null
          - unique
      - name: updated_at
        description: Latest source update timestamp.
        data_tests:
          - not_null
      - name: restaurant_id
        description: Restaurant owning the food item.
        data_tests:
          - relationships:
              to: ref('stg_restaurants')
              field: restaurant_id

  - name: stg_orders
    description: Incremental current-state order staging table; MERGE key is order_id.
    columns:
      - name: order_id
        description: Order business key.
        data_tests:
          - not_null
          - unique
      - name: updated_at
        description: Latest source update timestamp.
        data_tests:
          - not_null
      - name: order_status
        description: Current order status.
        data_tests:
          - accepted_values:
              values:
                - DELIVERED
                - CANCELLED
                - PENDING
      - name: customer_id
        description: Customer placing the order.
        data_tests:
          - relationships:
              to: ref('stg_customers')
              field: customer_id
      - name: restaurant_id
        description: Restaurant receiving the order.
        data_tests:
          - relationships:
              to: ref('stg_restaurants')
              field: restaurant_id
      - name: food_item_id
        description: Food item in the order.
        data_tests:
          - relationships:
              to: ref('stg_food_items')
              field: food_item_id
```

Add `not_null` to foreign keys only if the business rules require them
to be mandatory. Relationship tests validate matching parent keys for
non-null child values.

Run Silver:

``` powershell
dbt ls --select "path:models/silver"
dbt run --select "path:models/silver"
dbt test --select "path:models/silver"
```

Ephemeral models are inlined into downstream SQL; they are not
separately materialized.

------------------------------------------------------------------------

## 7. Customer snapshot --- when to run it

Only customers use SCD Type 2 in this design.

-   Customers: SCD Type 2 via dbt snapshot.
-   Restaurants: Type 1 current-state dimension.
-   Food items: Type 1 current-state dimension.
-   Orders: current-state incremental fact, not a Type 2 dimension.

Snapshot file:

``` text
snapshots/dim_customers.yml
```

Example timestamp-strategy definition:

``` yaml
snapshots:
  - name: snap_customers
    relation: ref('stg_customers')
    config:
      schema: silver
      unique_key: customer_id
      strategy: timestamp
      updated_at: updated_at
```

Use the syntax compatible with the installed dbt version and the
existing project. Do not mix snapshot configuration styles without
checking your dbt version.

### First execution

After the initial Silver load:

``` powershell
dbt snapshot
```

This creates the snapshot relation, expected in this project to be
`food_order.silver.snap_customers` if the catalog and schema
configuration match.

### Subsequent executions

After every successful Silver update:

``` powershell
dbt run --select "path:models/silver"
dbt snapshot
```

The snapshot must run after Silver so it sees the latest Silver state.
If multiple changes to the same customer are overwritten before the
snapshot runs, intermediate states cannot be recovered.

------------------------------------------------------------------------

## 8. Integer surrogate-key registry macros

The project uses a persistent Delta registry to assign integer surrogate
keys instead of exposing long MD5 strings.

Expected registry concept for the ordered-allocation version of the macro:

```sql
CREATE TABLE IF NOT EXISTS food_order.gold.surrogate_key_registry (
    surrogate_key BIGINT NOT NULL,
    entity_name STRING NOT NULL,
    natural_key_hash STRING NOT NULL
)
USING DELTA;
```

This version deliberately uses a regular `BIGINT` column rather than
`GENERATED ALWAYS AS IDENTITY`, because the ordered-allocation macro
computes and inserts the integer value itself.

The combined registry approach discussed in the project uses a registry
relation such as:

``` text
food_order.gold.surrogate_key_registry
```

It stores:
- `surrogate_key` — explicitly allocated BIGINT value;
- `entity_name` — customer, restaurant, food_item, or order;
- `natural_key_hash` — stable hash of the natural key/version.

The helper hash macro normalizes natural-key fields and hashes them.
`sync_surrogate_key_registry` inserts registry entries that do not
exist. `generate_surrogate_key` looks up the persistent BIGINT key for
the row.

For customers, the registry identity must distinguish each SCD Type 2
version. The customer natural-key hash should include both `customer_id`
and `dbt_valid_from` (or the corresponding version-start timestamp), not
just `customer_id`.

### One-command synchronization

The combined macro file is:

``` text
macros/sync_all_surrogate_key_registries.sql
```

Run it after the input relations exist:

``` powershell
dbt run-operation sync_all_surrogate_key_registries
```

It must be able to read: - `food_order.silver.snap_customers`; -
`food_order.silver.stg_restaurants`; -
`food_order.silver.stg_food_items`; - `food_order.silver.stg_orders`.

Check that these names match the actual relation names and that the
macro's hash helper is present.

**Ordering behavior of the current allocation design:**
- On an empty registry, the initial batch is assigned integers using
  `ROW_NUMBER()` ordered by the configured natural-key fields. For
  customers, the sort uses `customer_id` and `dbt_valid_from`.
- On later runs, already registered key mappings are retained. Newly
  seen keys are assigned values after the current maximum for that
  entity; they do not get inserted into the middle of the existing
  sequence.
- Each `entity_name` has its own sequence, so customer keys, restaurant
  keys, food-item keys, and order keys are numbered independently.
- Run registry synchronization sequentially. Do not run two registry
  writes concurrently.

**Existing-registry warning:** If you previously created the registry
with `surrogate_key BIGINT GENERATED ALWAYS AS IDENTITY`, the revised
macro that inserts explicit `surrogate_key` values is not compatible
with that table definition. In development only, and only if no
established fact/OBT/aggregate data depends on the old key values, reset
the old registry once and rebuild the affected Gold dimensions, fact,
OBT, and aggregates. Never drop a registry in an established pipeline
without planning a coordinated key migration.

### When to synchronize

-   First build: after Silver and the first customer snapshot, before
    Gold models.
-   Later runs: after Silver and snapshot updates, before
    rebuilding/updating Gold models.

------------------------------------------------------------------------

## 8A. Macro files: complete responsibilities

The `macros/` folder contains three files in this design.

### `macros/generate_schema_name.sql`

Controls the schema name dbt assigns to models and snapshots with a
custom schema configuration. The complete macro is shown in Section 1.
It is used together with the `+schema` folder mappings in `dbt_project.yml`.

### `macros/generate_surrogate_key.sql`

Contains the helper hash, registry synchronization, and key lookup
macros used by the Gold dimensions and fact. Keep the three macro
definitions in one file if that is how your current project is organized:

- `surrogate_key_hash(field_list)`: creates a stable internal hash from
  the natural-key fields.
- `sync_surrogate_key_registry(...)`: adds unseen natural-key hashes to
  the persistent registry.
- `generate_surrogate_key(field_list, entity_name)`: looks up the
  assigned BIGINT key for the current row.

The hash is an internal lookup value; the exposed `customer_key`,
`restaurant_key`, `food_item_key`, and `order_key` are integers.

For customer SCD Type 2, use both `customer_id` and `dbt_valid_from`
when creating the registry key so each historical version gets a
different surrogate key.

### `macros/sync_all_surrogate_key_registries.sql`

Calls the synchronization macro for the four entities in sequence:

1. Customers, from `food_order.silver.snap_customers`, using
   `customer_id` and `dbt_valid_from`.
2. Restaurants, from `food_order.silver.stg_restaurants`, using
   `restaurant_id`.
3. Food items, from `food_order.silver.stg_food_items`, using
   `food_item_id`.
4. Orders, from `food_order.silver.stg_orders`, using `order_id`.

Run all four with one command, after Silver and the customer snapshot
relations have been updated:

```powershell
dbt run-operation sync_all_surrogate_key_registries
```

The relation names and catalog/schema in the macro must match the
actual deployed Databricks relations. The registry macro is a
`run-operation`; it is not automatically executed by `dbt run`.

---

## 9. Gold dimensions

Files:

``` text
models/gold/dimensions/
├── dim_customers.sql
├── dim_restaurants.sql
├── dim_food_items.sql
└── dim_date.sql
```

-   `dim_customers`: reads `snap_customers`, has one row per customer
    version, and carries effective dating (`effective_from`,
    `effective_to`, `is_current`).
-   `dim_restaurants`: Type 1 current-state dimension, one row per
    restaurant.
-   `dim_food_items`: Type 1 current-state dimension, one row per food
    item.
-   `dim_date`: generated calendar dimension from 2024-01-01 through
    2028-12-31.

The inclusive date range contains 1,827 dates. The date model includes
`date_key` (YYYYMMDD integer), `date_day`, `day_of_month`,
`month_number`, `month_name`, `quarter_number`, `year_number`,
`day_of_week`, and `is_weekend`.

Run all four dimensions together:

``` powershell
dbt ls --select "path:models/gold/dimensions"
dbt run --select "path:models/gold/dimensions"
dbt test --select "path:models/gold/dimensions"
```

The directory selector runs models in that directory. It does not
automatically rebuild upstream dependencies unless graph operators are
added. Silver and snapshot relations must already exist.

------------------------------------------------------------------------

## 10. Gold fact --- `fact_orders.sql`

`fact_orders` is the order-header fact with one row per `order_id`. It
joins the customer, restaurant, and food-item dimensions, derives
`order_date_key`, calculates gross/net/total amounts and delivery
duration, and uses incremental Delta MERGE.

### Jinja loop decision

A Jinja loop is useful in `fact_orders.sql` because customer,
restaurant, and food-item joins share a repeated pattern. Define the
dimension metadata once, then loop to generate surrogate-key selections
and joins. Use a conditional for the customer SCD Type 2 effective-date
range:

``` jinja
{% if dimension.effective_dating %}
AND o.order_timestamp >= {{ dimension.alias }}.effective_from
AND o.order_timestamp < {{ dimension.alias }}.effective_to
{% endif %}
```

The loop is a maintainability choice, not a technical requirement.
Compile and inspect the generated SQL before execution.

The fact's customer join must resolve the customer version valid at
order time. Restaurant and food-item Type 1 joins do not need effective
dating.

Run after dimensions and registries are ready:

``` powershell
dbt run --select fact_orders
dbt test --select fact_orders
```

If a dimension key changes and old fact rows must be restated, a normal
incremental run that only processes recently updated orders may not
update every historical fact. Plan a restatement/full-refresh strategy
if required.

------------------------------------------------------------------------

## 11. OBT and aggregates

### OBT

File: `models/gold/obt/obt_order_analytics.sql`

Join `fact_orders` to: - `dim_customers`; - `dim_restaurants`; -
`dim_food_items`; - `dim_date`.

Keep these joins explicit. The OBT selects different descriptive
attributes from each dimension, so a Jinja loop would add complexity
without much benefit.

``` powershell
dbt run --select obt_order_analytics
dbt test --select obt_order_analytics
```

### Aggregates

``` text
models/gold/aggregates/
├── agg_daily_sales.sql
├── agg_restaurant_performance.sql
├── agg_customer_behavior.sql
└── agg_food_item_performance.sql
```

Run together:

``` powershell
dbt ls --select "path:models/gold/aggregates"
dbt run --select "path:models/gold/aggregates"
dbt test --select "path:models/gold/aggregates"
```

The uniqueness tests must match the actual grain. For example,
`order_date_key` is unique only if `agg_daily_sales` has exactly one row
per date. If it groups by date plus restaurant, test that composite
grain instead.

------------------------------------------------------------------------

## 12. Gold properties.yml

Use descriptions and block-list YAML syntax:

``` yaml
version: 2

models:
  - name: dim_customers
    description: >
      Customer dimension with SCD Type 2 effective dating.
      Each customer can have multiple historical versions.
    columns:
      - name: customer_key
        description: Integer surrogate key for a customer version.
        data_tests:
          - not_null
          - unique
      - name: customer_id
        description: Stable source customer business key.
        data_tests:
          - not_null
      - name: effective_from
        description: Timestamp when this customer version became valid.
        data_tests:
          - not_null
      - name: effective_to
        description: Timestamp when this customer version stopped being valid.
        data_tests:
          - not_null
      - name: is_current
        description: Indicates whether this is the current customer version.
        data_tests:
          - not_null
          - accepted_values:
              values:
                - true
                - false

  - name: dim_restaurants
    description: Current-state Type 1 restaurant dimension.
    columns:
      - name: restaurant_key
        description: Integer restaurant surrogate key.
        data_tests:
          - not_null
          - unique
      - name: restaurant_id
        description: Source restaurant business key.
        data_tests:
          - not_null
          - unique

  - name: dim_food_items
    description: Current-state Type 1 food item dimension.
    columns:
      - name: food_item_key
        description: Integer food item surrogate key.
        data_tests:
          - not_null
          - unique
      - name: food_item_id
        description: Source food item business key.
        data_tests:
          - not_null
          - unique

  - name: dim_date
    description: Calendar dimension for date-based reporting.
    columns:
      - name: date_key
        description: Integer date key in YYYYMMDD format.
        data_tests:
          - not_null
          - unique
      - name: date_day
        description: Calendar date.
        data_tests:
          - not_null
          - unique

  - name: fact_orders
    description: Incremental order-header fact with one row per order_id.
    columns:
      - name: order_id
        description: Source order business key and MERGE key.
        data_tests:
          - not_null
          - unique
      - name: order_key
        description: Integer surrogate key for the order.
        data_tests:
          - not_null
          - unique
      - name: customer_key
        description: Customer version valid at order time.
        data_tests:
          - not_null
          - relationships:
              to: ref('dim_customers')
              field: customer_key
      - name: restaurant_key
        description: Restaurant dimension surrogate key.
        data_tests:
          - not_null
          - relationships:
              to: ref('dim_restaurants')
              field: restaurant_key
      - name: food_item_key
        description: Food item dimension surrogate key.
        data_tests:
          - not_null
          - relationships:
              to: ref('dim_food_items')
              field: food_item_key
      - name: order_date_key
        description: Date key derived from order_timestamp.
        data_tests:
          - not_null
          - relationships:
              to: ref('dim_date')
              field: date_key

  - name: obt_order_analytics
    description: Wide order-level analytics table joining the fact and dimensions.
    columns:
      - name: order_id
        description: One row per order in the OBT.
        data_tests:
          - not_null
          - unique

  - name: agg_daily_sales
    description: Daily sales metrics, assuming one row per calendar date.
    columns:
      - name: order_date_key
        description: Calendar date grain of the aggregate.
        data_tests:
          - not_null
          - unique

  - name: agg_restaurant_performance
    description: Restaurant performance metrics, assuming one row per restaurant.
    columns:
      - name: restaurant_id
        description: Restaurant grain of the aggregate.
        data_tests:
          - not_null
          - unique

  - name: agg_customer_behavior
    description: Customer behavior metrics, assuming one row per customer.
    columns:
      - name: customer_id
        description: Customer grain of the aggregate.
        data_tests:
          - not_null
          - unique

  - name: agg_food_item_performance
    description: Food item performance metrics, assuming one row per food item.
    columns:
      - name: food_item_id
        description: Food item grain of the aggregate.
        data_tests:
          - not_null
          - unique
```

Before applying the properties, confirm the model's actual grain and
column names. If an aggregate has multiple rows per date/customer/etc.,
its unique test must cover the real composite grain. Likewise, only use
`not_null` on fact foreign keys if every fact row is required to have a
matching dimension row.

------------------------------------------------------------------------

## 13. Existing singular test: `tests/dim_date_row_count.sql`

Keep the existing file in the `tests/` folder. It is a singular dbt data
test and does not need an entry in `properties.yml`.

### A. Formal dbt test version

This returns only failing rows. Zero rows means the test passes:

``` sql
-- Validate that dim_date contains exactly 1,827 calendar records.

WITH date_count AS (

    SELECT COUNT(*) AS actual_count
    FROM {{ ref('dim_date') }}

)

SELECT
    actual_count,
    1827 AS expected_count
FROM date_count
WHERE actual_count <> 1827
```

Execute it through dbt:

``` powershell
dbt test --select dim_date_row_count
```

### B. Display-count version for the SQL result grid

If you want to see the actual count as a visible row when using the
Databricks SQL editor's Execute Query action, use:

``` sql
WITH date_count AS (

    SELECT COUNT(*) AS actual_count
    FROM {{ ref('dim_date') }}

)

SELECT
    actual_count,
    1827 AS expected_count,
    CASE
        WHEN actual_count = 1827 THEN 'PASS'
        ELSE 'FAIL'
    END AS test_status
FROM date_count
```

This returns one row such as `1827 | 1827 | PASS`. It is a display
query, not a formal passing singular test, because it always returns a
row.

### UI and dbt distinction

-   Databricks **Execute Query** executes SQL directly and displays a
    result grid.
-   `dbt run` builds dbt models.
-   `dbt test` executes dbt tests.
-   `{{ ref('dim_date') }}` resolves the model relation and establishes
    a dependency; it does not create the table.
-   If `food_order.gold.dim_date` does not exist, the test query fails
    with `TABLE_OR_VIEW_NOT_FOUND`. Build it first.

``` powershell
dbt run --select dim_date
dbt test --select dim_date_row_count
```

A 500-row SQL preview limit does not mean the date table contains only
500 records. The date range 2024-01-01 to 2028-12-31 contains 1,827
dates.

------------------------------------------------------------------------

## 14. First-time end-to-end command sequence

Run each phase in this order from `dbt_foodorder/`.

### Phase 0 --- validate

``` powershell
dbt debug
dbt parse
```

### Phase 1 --- Bronze

Complete the Lakeflow Connect Raw ingestion first.

``` powershell
dbt run --select "path:models/bronze"
dbt test --select "path:models/bronze"
```

### Phase 2 --- quarantine

``` powershell
dbt run --select "path:models/quarantine"
dbt test --select "path:models/quarantine"
```

### Phase 3 --- Silver

``` powershell
dbt run --select "path:models/silver"
dbt test --select "path:models/silver"
```

### Phase 4 --- first customer snapshot

``` powershell
dbt snapshot
```

### Phase 5 --- synchronize all integer key registries

``` powershell
dbt run-operation sync_all_surrogate_key_registries
```

### Phase 6 --- Gold dimensions

``` powershell
dbt ls --select "path:models/gold/dimensions"
dbt run --select "path:models/gold/dimensions"
dbt test --select "path:models/gold/dimensions"
```

### Phase 7 --- fact

``` powershell
dbt run --select fact_orders
dbt test --select fact_orders
```

### Phase 8 --- OBT

``` powershell
dbt run --select obt_order_analytics
dbt test --select obt_order_analytics
```

### Phase 9 --- aggregates

``` powershell
dbt run --select "path:models/gold/aggregates"
dbt test --select "path:models/gold/aggregates"
```

### Phase 10 --- singular date count test

``` powershell
dbt test --select dim_date_row_count
```

### Phase 11 --- broader project validation

After the individual steps work:

``` powershell
dbt build
```

`dbt build` builds and tests selected resources in DAG order, including
snapshots where applicable. For this project, preserve the explicit
first-run sequence for the initial snapshot and custom registry setup;
do not assume `dbt build` will perform the registry `run-operation`
automatically.

------------------------------------------------------------------------

## 15. Useful dbt command reference

  -------------------------------------------------------------------------------------------
  Command                                                 Purpose
  ------------------------------------------------------- -----------------------------------
  `dbt --version`                                         Show dbt Core and adapter versions

  `dbt debug`                                             Check profile and warehouse
                                                          connection

  `dbt parse`                                             Parse project files

  `dbt compile`                                           Compile Jinja and refs; does not
                                                          materialize models

  `dbt compile --select fact_orders`                      Compile one model

  `dbt ls --select "path:models/gold/dimensions"`         List models in the dimensions
                                                          directory

  `dbt run --select dim_date`                             Build the date dimension

  `dbt run --select "path:models/gold/dimensions"`        Build all models in that directory

  `dbt test --select dim_date`                            Run tests associated with the model

  `dbt test --select dim_date_row_count`                  Run the singular test by filename
                                                          stem

  `dbt snapshot`                                          Run configured snapshots

  `dbt run-operation sync_all_surrogate_key_registries`   Execute the combined registry macro

  `dbt run --select fact_orders`                          Build/update the fact

  `dbt run --select obt_order_analytics`                  Build the OBT

  `dbt build`                                             Build and test selected resources
  -------------------------------------------------------------------------------------------

Selection examples:

``` powershell
# One model
dbt run --select dim_date

# A directory
dbt run --select "path:models/gold/dimensions"

# A model and its upstream dependencies
dbt run --select "+fact_orders"

# A model and its downstream dependents
dbt run --select "fact_orders+"

# A model, upstream dependencies, and downstream dependents
dbt build --select "+fact_orders+"
```

Graph selection operators do not replace deliberate snapshot/registry
sequencing. In particular, the registry synchronization is a
`run-operation`, not a model.

------------------------------------------------------------------------

## 16. Routine subsequent pipeline execution

After the initial setup, a normal run follows this order:

1.  Complete Lakeflow Connect ingestion from Neon to Raw.
2.  Run Bronze.
3.  Run quarantine.
4.  Run Silver.
5.  Run customer snapshot.
6.  Synchronize integer surrogate-key registries.
7.  Update Gold dimensions.
8.  Update `fact_orders`.
9.  Update OBT.
10. Update aggregates.
11. Run tests.

Commands:

``` powershell
dbt run --select "path:models/bronze"
dbt run --select "path:models/quarantine"
dbt run --select "path:models/silver"
dbt snapshot
dbt run-operation sync_all_surrogate_key_registries
dbt run --select "path:models/gold/dimensions"
dbt run --select fact_orders
dbt run --select obt_order_analytics
dbt run --select "path:models/gold/aggregates"
dbt test
```

The ingestion must finish successfully before dbt begins. Incremental
models should be idempotent, but confirm their actual merge keys and
source cursor behavior.

------------------------------------------------------------------------

## 17. Troubleshooting

### `TABLE_OR_VIEW_NOT_FOUND` for `dim_date`

-   Build it with `dbt run --select dim_date`.
-   Check the configured catalog/schema and compiled relation name.
-   Ensure the test points to the same target environment.
-   A SQL preview is not proof that a persistent table exists.

### Singular test returns zero rows

For the formal test with `WHERE actual_count <> 1827`, zero returned
rows means PASS. Use the display-count query if you want to see `1827`
in the result grid.

### Only 500 rows appear in the editor

The SQL editor may cap the preview at 500 rows. Use `COUNT(*)` or the
singular test to validate the full table.

### Duplicate matches in incremental MERGE

-   Check whether Bronze contains multiple rows for one primary key.
-   Deduplicate in the ephemeral model before Silver MERGE.
-   Add a deterministic tie-breaker when `updated_at` can tie.
-   ROW_NUMBER keeps only the latest row; it does not preserve every
    change.

### Snapshot missed an intermediate customer value

-   Confirm snapshot ran after Silver.
-   Confirm the intermediate source version survived ingestion.
-   If the current-state connector overwrote it, snapshot cannot
    reconstruct it.
-   Use actual CDC or append-only change history to preserve every
    event.

### Integer keys are not assigned in natural-key order

Identity columns provide unique integer keys but do not promise C00001
gets 1, C00002 gets 2, etc. Strict ordered assignment requires a
different controlled allocation method.

### Fact relationship tests fail

-   Confirm registry synchronization completed before building the fact.
-   Confirm the customer SCD Type 2 join finds exactly one version valid
    at the order timestamp.
-   Confirm the order timestamp falls in the customer's effective
    interval.
-   Confirm restaurant and food-item dimension rows exist for the
    order's business keys.

------------------------------------------------------------------------

## 18. Final project decisions

  Topic                Decision
  -------------------- -------------------------------------------------------------
  Source               Neon PostgreSQL
  Ingestion            Databricks Lakeflow Connect UI
  Cursor               `updated_at`
  Entity key           Source primary key
  Raw                  Connector-managed; verify current-state vs history behavior
  Bronze               dbt source-aligned layer
  Quarantine           Separate rejected-record layer
  Silver helpers       Four ephemeral models
  Silver               Incremental Delta MERGE
  Customer history     dbt snapshot, SCD Type 2
  Restaurant history   Type 1
  Food item history    Type 1
  Orders               Incremental fact; no `dim_orders`
  Date dimension       Generated 2024-01-01 through 2028-12-31
  Surrogate keys       Persistent integer registry
  Fact joins           Jinja loop is useful for repeated dimension joins
  OBT joins            Explicit SQL is clearer
  Date-count test      Existing singular SQL test in `tests/`
  Orchestration        Dagster is the planned full orchestrator

------------------------------------------------------------------------

## 19. Final checklist

### First-time setup

-   [ ] Confirm Neon → Raw ingestion.
-   [ ] `dbt debug`
-   [ ] Build and test Bronze.
-   [ ] Build and test quarantine.
-   [ ] Build and test Silver.
-   [ ] Run the first `dbt snapshot`.
-   [ ] Run `dbt run-operation sync_all_surrogate_key_registries`.
-   [ ] Build and test Gold dimensions.
-   [ ] Build and test `fact_orders`.
-   [ ] Build and test OBT.
-   [ ] Build and test aggregates.
-   [ ] Run `dbt test --select dim_date_row_count`.

### Every subsequent pipeline run

-   [ ] Complete Lakeflow Connect ingestion.
-   [ ] Run Bronze.
-   [ ] Run quarantine.
-   [ ] Run Silver.
-   [ ] Run customer snapshot.
-   [ ] Synchronize surrogate-key registries.
-   [ ] Update Gold dimensions.
-   [ ] Update fact.
-   [ ] Update OBT.
-   [ ] Update aggregates.
-   [ ] Run tests.

**Final reminder:** `ref()` resolves a dbt relation and creates a
dependency; it does not upload a SQL file or create the referenced
table. dbt creates the Databricks relation when the model is executed.
