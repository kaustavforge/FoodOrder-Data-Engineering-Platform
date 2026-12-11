# FoodOrder Data Engineering Platform — Dagster Build & Run Guide

A practical rebuild playbook for the Dagster orchestration currently used in the FoodOrder project. It records the architecture, the dbt changes required for Dagster lineage, the order in which to create the files, the purpose of each Dagster component, and the commands to use during development and normal execution.

> **Scope:** This guide documents the current design: Neon PostgreSQL is the source; Databricks Lakeflow Connect is configured through the Databricks UI to ingest into the Raw layer; a Databricks Job triggers that ingestion; Dagster orchestrates the Databricks Job and dbt; dbt builds Bronze, Quarantine, Silver, the customer snapshot, and Gold. The design does not use a Python JDBC connection to Databricks and does not use Databricks Asset Bundles.

---

## 1. Architecture at a glance

```text
Neon PostgreSQL
      |
      | Databricks Lakeflow Connect (configured in Databricks UI)
      v
Databricks Lakeflow Connect Pipeline: food_order_ingestion
      |
      | Existing Databricks Job: FoodOrder_Neon_Raw_Ingestion
      v
Databricks Unity Catalog
  food_order.raw
      |
      | Dagster starts and monitors the Databricks Job
      | Dagster records Raw/source assets for lineage
      v
DBT (dbt Core + dbt-databricks)
  Bronze
      |
  Quarantine
      |
  Silver staging (incremental models)
      |
  Customer snapshot (SCD Type 2)
      |
  Surrogate-key registry synchronization (dbt macro)
      |
  Gold dimensions
      |
  Gold fact_orders
      |
  Gold OBT and aggregates
      |
  dbt data tests
```

### Main responsibilities

| Component | Responsibility |
|---|---|
| Neon PostgreSQL | Operational source database containing customers, restaurants, food items, and orders. |
| Lakeflow Connect | Replicates the source tables into Databricks Raw. It is configured in the Databricks UI. |
| Databricks Job | Runs the existing Lakeflow Connect pipeline. Dagster triggers this Job through the Databricks SDK. |
| Databricks Raw | Holds the ingested source tables in `food_order.raw`. |
| Dagster | Orchestrates the Databricks Job and dbt work, tracks assets, dependencies, checks, runs, and schedules. |
| dbt Core + dbt-databricks | Builds the transformations and tests in Databricks. |
| Unity Catalog | Organizes the catalog and schemas used by the layers. |

### Unity Catalog layout

```text
food_order
├── raw          # Lakeflow Connect destination tables
├── bronze       # dbt Bronze models
├── quarantine   # invalid or rejected records
├── silver       # cleaned and standardized staging models
└── gold         # dimensions, facts, OBT, aggregates
```

The dbt source `raw_foodorder` points to catalog `food_order`, schema `raw`.

---

## 2. What Dagster is responsible for

The Dagster run has two broad sections:

1. **Ingestion section:** trigger the existing Databricks Job, wait for it to finish, and record the Raw/source assets in Dagster's lineage.
2. **Transformation section:** execute the dbt asset definitions in the correct order.

Dagster does not itself copy the Neon tables into Databricks. The Databricks Lakeflow Connect pipeline performs that ingestion. Dagster triggers and monitors the Databricks Job that runs the pipeline.

The Raw/source assets shown in Dagster are also important for lineage. They describe the tables made available by the ingestion process; they are not separate Python JDBC ingestion jobs.

### Dagster asset groups: where each group name comes from

The Global Asset Lineage view currently shows two main groups:

| Dagster group | Assets placed in the group | Where the group is assigned |
|---|---|---|
| `databricks_ingestion` | `neon_lakeflow_ingestion`, `raw_landing_batch`, and the Raw source-table assets (customers, restaurants, food items, orders) | Explicitly in the Python asset definitions using `group_name="databricks_ingestion"`. In this project it is set in `assets/source_assets.py`, `assets/raw_landing_assets.py`, and `assets/raw_table_assets.py`, as applicable. |
| `foodorder_dbt` | dbt models and the customer snapshot | In `dbt_foodorder/dbt_project.yml`, under `+meta: dagster: group: foodorder_dbt`. |

**What is Dagster's default group?** Dagster places an asset in the group named `default` if no group is assigned. Our ingestion assets do not use that default: this project explicitly assigns `group_name="databricks_ingestion"` in Python. The dbt group is assigned separately through YAML metadata. Keep these two configuration locations distinct. ([Dagster asset groups documentation](https://docs.dagster.io/guides/build/assets/metadata-and-tags/groups))

---

## 3. Project folder structure

The following is the logical structure to rebuild. Some helper files can have slightly different names in the local project; preserve the names already imported by your `definitions.py`.

```text
Food_Order_Project/
│
├── .env
├── pyproject.toml
├── uv.lock
│
├── dbt_foodorder/
│   ├── dbt_project.yml
│   ├── profiles.yml                 # if kept inside the project; otherwise use DBT_PROFILES_DIR
│   ├── models/
│   │   ├── sources/
│   │   │   └── sources.yml
│   │   ├── bronze/
│   │   │   ├── br_customers.sql
│   │   │   ├── br_restaurants.sql
│   │   │   ├── br_food_items.sql
│   │   │   └── br_orders.sql
│   │   ├── quarantine/
│   │   │   ├── quarantine_customers.sql
│   │   │   ├── quarantine_restaurants.sql
│   │   │   ├── quarantine_food_items.sql
│   │   │   └── quarantine_orders.sql
│   │   ├── silver/
│   │   │   ├── ephemeral/            # helper/intermediate SQL models, if used
│   │   │   └── staging/
│   │   │       ├── stg_customers.sql
│   │   │       ├── stg_restaurants.sql
│   │   │       ├── stg_food_items.sql
│   │   │       └── stg_orders.sql
│   │   └── gold/
│   │       ├── dimensions/
│   │       ├── facts/
│   │       ├── obt/
│   │       └── aggregates/
│   ├── snapshots/
│   │   └── dim_customers.yml
│   ├── macros/
│   │   └── ...                       # includes surrogate-key registry macros
│   ├── tests/
│   │   └── dim_date_row_count.sql
│   └── target/                       # generated by dbt; do not hand-edit
│
└── dagster/
    ├── workspace.yaml
    └── foodorder_dagster/
        ├── __init__.py
        ├── definitions.py
        ├── assets/
        │   ├── source_assets.py
        │   ├── raw_landing_assets.py
        │   ├── raw_table_assets.py
        │   └── dbt_assets.py
        ├── checks/
        │   └── pipeline_checks.py
        ├── resources/
        │   ├── databricks_resource.py
        │   └── dbt_resource.py
        └── jobs/
            ├── foodorder_pipeline.py
            └── dbt_reprocess_job.py
```

### File responsibilities

| File | What it does | Create it when |
|---|---|---|
| `workspace.yaml` | Tells Dagster where the Python code location/package is. | First, when setting up Dagster. |
| `resources/dbt_resource.py` | Defines the dbt project location, manifest, and `DbtCliResource`. | After dbt project exists and can compile. |
| `resources/databricks_resource.py` | Authenticates to Databricks, starts the configured Job, polls its run, and reports its result. | Before writing the ingestion asset. |
| `assets/source_assets.py` | Defines the `neon_lakeflow_ingestion` asset which calls the Databricks resource. | After Databricks resource. |
| `assets/raw_landing_assets.py` | Defines the Raw landing/batch marker asset downstream of ingestion. | After ingestion asset. |
| `assets/raw_table_assets.py` | Defines the four Raw source-table assets used for lineage: customers, restaurants, food items, orders. | After Raw landing marker and dbt source metadata are planned. |
| `checks/pipeline_checks.py` | Checks the ingestion result, including successful Databricks Job completion and readiness. | After ingestion assets. |
| `assets/dbt_assets.py` | Exposes the dbt model groups as Dagster assets and runs the dbt commands. | After dbt resource and dbt manifest exist. |
| `jobs/foodorder_pipeline.py` | Defines `foodorder_pipeline_job`, the full asset job that selects all registered assets, including Databricks ingestion and dbt assets. | After all assets are registered. |
| `jobs/dbt_reprocess_job.py` | Defines `dbt_reprocess_from_existing_raw_job`, which selects only the dbt asset definitions and reuses the Raw data already in Databricks. It does not trigger ingestion. | After dbt assets are registered. |
| `definitions.py` | Registers assets, checks, both jobs, schedules, and resources in one `Definitions` object. | Last, after the component files exist. |

---

## 4. Rebuild order from an empty project

Build the project in this order. Do not start with Dagster code before the dbt project can compile and run independently.

### Phase 1 — Set up the source and Databricks ingestion

1. Create/prepare the Neon PostgreSQL database and source tables.
2. In Databricks, configure Lakeflow Connect through the UI to ingest the four source tables.
3. Set the destination to catalog `food_order`, schema `raw`.
4. Create and test the Lakeflow Connect pipeline named `food_order_ingestion`.
5. Create a Databricks Job that runs the existing pipeline. The project used a Job named `FoodOrder_Neon_Raw_Ingestion`.
6. Record the Databricks Job ID and put it in `.env`; do not hard-code credentials or IDs in Python.
7. Run the Databricks Job once manually and verify the four Raw tables exist before moving to dbt.

The previously used Databricks Job ID was `999796151557878`. Treat this as project-specific configuration and re-check the ID in the workspace if the Job is recreated.

### Phase 2 — Build dbt before Dagster

1. Create `dbt_foodorder/dbt_project.yml`.
2. Configure the `profiles.yml` target for the Databricks adapter, preferably using environment variables for host, token, catalog, and schema.
3. Create `models/sources/sources.yml` for the four Raw tables.
4. Create Bronze models reading from `source('raw_foodorder', ...)`.
5. Create Quarantine models for invalid records.
6. Create Silver staging models, using `ref()` to connect to the upstream dbt models.
7. Create the customer SCD Type 2 snapshot.
8. Create the surrogate-key registry macros and the `sync_all_surrogate_key_registries` operation.
9. Create Gold dimensions, fact, OBT, and aggregates using `ref()` dependencies.
10. Create model property YAML tests and singular SQL tests.
11. Verify dbt using `dbt debug`, `dbt parse`, and `dbt compile` before any Dagster integration.

**Important materialization check:** One of the recorded Dagster runs showed `br_customers`, `br_food_items`, `br_orders`, and `br_restaurants` being created as **tables** (`sql table model`). If your intended design is for Bronze models to be views, verify their model-level or folder-level `materialized` configuration. The actual materialization is controlled by dbt configuration, not by Dagster.

### dbt_project.yml — Dagster group metadata and layer configuration

The project also uses `dbt_project.yml` to tell `dagster-dbt` how to group the dbt assets in the Dagster UI and to set default materializations, schemas, and Delta file formats by folder. This is separate from `sources.yml`: `dbt_project.yml` configures dbt models/snapshots, while `sources.yml` maps external Raw source tables to their Dagster asset keys.

The relevant pattern from the current project is:

```yaml
models:
  dbt_foodorder:
    +meta:
      dagster:
        group: foodorder_dbt

    bronze:
      +materialized: table
      +file_format: delta
      +schema: bronze

    quarantine:
      +materialized: table
      +file_format: delta
      +schema: quarantine

    silver:
      +materialized: incremental
      +incremental_strategy: merge
      +file_format: delta
      +schema: silver

      ephemeral:
        +materialized: ephemeral

    gold:
      +materialized: table
      +file_format: delta
      +schema: gold

      dimensions:
        +materialized: table

      facts:
        +materialized: incremental
        +incremental_strategy: merge

      obt:
        +materialized: table

      aggregates:
        +materialized: table

snapshots:
  dbt_foodorder:
    +meta:
      dagster:
        group: foodorder_dbt
```

How to read these settings:

| Configuration | Meaning in this project |
|---|---|
| `models: dbt_foodorder: +meta: dagster: group: foodorder_dbt` | Assigns the dbt model assets to the `foodorder_dbt` group in Dagster's asset views. The `+` makes the config apply to resources below that project path unless overridden. |
| `snapshots: dbt_foodorder: +meta: dagster: group: foodorder_dbt` | Applies the same Dagster group to snapshot assets, because snapshots live under the separate `snapshots:` configuration tree. |
| `+materialized: table` | Builds a physical table. |
| `+materialized: incremental` and `+incremental_strategy: merge` | Builds/updates an incremental table using the merge strategy; the model SQL must also define the appropriate `unique_key` and incremental logic. |
| `+materialized: ephemeral` | Does not create a physical table or view; dbt inlines the model SQL into downstream models. |
| `+file_format: delta` | Requests Delta format for table materializations on the Databricks adapter. |
| `+schema: bronze` (or another layer name) | Assigns that layer's dbt schema configuration. The final relation name also depends on the project's target schema and any custom `generate_schema_name` macro. |

**Important Bronze design decision:** the screenshot/configuration currently used by this project says `bronze: +materialized: table`. That matches the previous run log showing `sql table model bronze.br_customers` and the other Bronze tables. Earlier project requirements also discussed Bronze SQL **views**. Those are two different designs: if you still want Bronze views, change only the Bronze setting to `+materialized: view` (and review/remove `+file_format: delta`, since a view is not a Delta table). If you keep the current setting as `table`, update the project documentation/README to describe Bronze as Delta tables. Do not assume Dagster changes a model from a view to a table; dbt controls this setting.

The folder names in `dbt_project.yml` must match the real directories under `models/`. For example, the `ephemeral:` configuration applies to models placed under `models/silver/ephemeral/`, and `dimensions`, `facts`, `obt`, and `aggregates` must match the corresponding Gold subfolders.

### Phase 3 — Create the Dagster resources

Create `resources/dbt_resource.py` first. It should:

- Point to the `dbt_foodorder` project directory.
- Point to the dbt manifest generated by `dbt parse`/`dbt compile` (normally `dbt_foodorder/target/manifest.json`).
- Build a `DbtCliResource` for running dbt commands.

Then create `resources/databricks_resource.py`. It should:

- Read Databricks host, token, and Job ID from environment variables.
- Use the Databricks SDK `WorkspaceClient`.
- Start the existing ingestion Job.
- Poll the Job run until it finishes.
- Return useful metadata, such as Job ID, run ID, lifecycle state, and result state.
- Raise an error or report failure if the Databricks Job fails.

Do not create a Python JDBC connection to Databricks for this design. Dagster uses the Databricks SDK to trigger the existing Job; Lakeflow Connect handles ingestion.

### Phase 4 — Create ingestion assets and checks

Create these in order:

1. `neon_lakeflow_ingestion`: calls the Databricks resource and waits for the Job to complete.
2. `raw_landing_batch`: depends on the ingestion asset and emits the landing/batch metadata that downstream Raw assets can depend on.
3. Raw table assets: represent the four ingested source tables in Dagster lineage. Their keys must match the dbt source `asset_key` metadata.
4. `lakeflow_update_succeeded`: an asset check that validates the ingestion result. The project check was designed around a successful Databricks result state and the ingestion-ready marker.

#### Assign the Databricks ingestion group in Python

The ingestion/Raw assets are grouped from their Python definitions, not from `dbt_project.yml`. In the relevant `@asset` / `@multi_asset` decorators in `source_assets.py`, `raw_landing_assets.py`, and `raw_table_assets.py`, the project uses this explicit group name:

```python
@asset(
    group_name="databricks_ingestion",
    # other asset arguments...
)
```

Apply the same `group_name="databricks_ingestion"` to each ingestion and Raw-lineage asset that should appear in that group. This name is not Dagster's default; it is deliberately assigned by this project. If you omit `group_name`, Dagster's default group is `default`.

Do not confuse the Raw table lineage assets with the physical Databricks tables. The physical tables are created/updated by Lakeflow Connect.

### Phase 5 — Connect dbt to Dagster

Create separate dbt asset definitions for the logical groups:

1. Bronze: `path:models/bronze`
2. Quarantine: `path:models/quarantine`
3. Silver: `path:models/silver`
4. Snapshot: `resource_type:snapshot`
5. Gold: `path:models/gold`

Use the same dbt manifest and `DbtCliResource`, but give each definition its own `select=` expression. This is what allows Dagster to understand which dbt nodes belong to each asset definition and to materialize selected subsets correctly.

The current pattern is:

```python
@dbt_assets(
    manifest=dbt_project.manifest_path,
    project=dbt_project,
    select="path:models/bronze",
)
def foodorder_bronze_assets(
    context: AssetExecutionContext,
    dbt: DbtCliResource,
):
    yield from dbt.cli(["build"], context=context).stream()
```

Repeat the pattern for the other groups, changing the function name and selector. For the snapshot definition, use `select="resource_type:snapshot"`.

The Gold definition has one extra operation: synchronize the surrogate-key registries after Silver and the snapshot have completed, then build Gold:

```python
context.log.info("Synchronizing surrogate-key registries.")
dbt.cli(["run-operation", "sync_all_surrogate_key_registries"]).wait()

yield from dbt.cli(["build"], context=context).stream()
```

The macro call is intentionally not passed the dbt asset execution context. The context-aware `dbt build` command is what streams model/test materializations into Dagster.

> Do not go back to one catch-all `@dbt_assets` definition that runs a long list of commands with `context=context`. The earlier implementation caused Dagster to append its default `fqn:*` asset selection to each command, so the intended Bronze-only command also built other layers. The separate definitions avoid that problem; the December 8 run log showed the Gold command as `dbt build --select path:models/gold` without the extra `fqn:*` selector.

### Phase 6 — Register everything

In `definitions.py`, register:

- Ingestion asset(s).
- Raw landing and Raw source assets.
- All five dbt asset definitions.
- The Lakeflow ingestion asset check.
- `foodorder_pipeline_job`, imported from `jobs/foodorder_pipeline.py`.
- `dbt_reprocess_from_existing_raw_job`, imported from `jobs/dbt_reprocess_job.py`.
- Any schedule you have explicitly configured.
- The Databricks and dbt resources.

#### The two saved jobs and their purpose

**1. `foodorder_pipeline_job` — full end-to-end pipeline**

- Defined in `dagster/foodorder_dagster/jobs/foodorder_pipeline.py`.
- Uses `AssetSelection.all()` in the current project.
- Selects the Databricks ingestion assets, Raw landing/source lineage assets, and all dbt asset definitions.
- Use it when you want Dagster to start the Databricks ingestion Job first and then process the downstream Raw/dbt asset graph.

**2. `dbt_reprocess_from_existing_raw_job` — dbt-only reprocessing**

- Defined in `dagster/foodorder_dagster/jobs/dbt_reprocess_job.py`.
- Selects the five dbt asset definitions: Bronze, Quarantine, Silver, Snapshot, and Gold.
- Does **not** select or trigger `neon_lakeflow_ingestion`, so it does not start a new Neon-to-Raw Databricks ingestion.
- Use it after changing dbt SQL, dbt model configuration, snapshots, macros, or tests when the existing Raw data is still the intended input.

Both jobs must be imported and included in the `jobs=[...]` argument of `Definitions`. Creating the job files alone does not register the jobs with the running Dagster code location. Jobs define which assets Dagster should execute; the actual transformation code remains in the asset definitions and dbt project.

A simplified shape is:

```python
from dagster import Definitions

# Import your assets, checks, jobs, and resource builders above.

defs = Definitions(
    assets=[
        neon_lakeflow_ingestion,
        raw_landing_batch,
        # Add the four Raw source-table assets here.
        foodorder_bronze_assets,
        foodorder_quarantine_assets,
        foodorder_silver_assets,
        foodorder_snapshot_assets,
        foodorder_gold_assets,
    ],
    asset_checks=[lakeflow_update_succeeded],
    jobs=[foodorder_pipeline_job, dbt_reprocess_job],
    resources={
        "databricks": DatabricksResource(),
        "dbt": build_dbt_resource(),
    },
)
```

Use the actual names and signatures from your files. If your `Definitions` currently registers additional Raw table assets, schedules, or checks, keep them; do not remove them when replacing the old single dbt asset definition.

---

## 5. What must change in dbt for Dagster

Dagster reads the dbt manifest. The manifest is the bridge between dbt models and Dagster assets. The following dbt conventions make that integration work.

### 5.1 Raw sources and Dagster asset keys

The source definition describes the existing Databricks Raw tables. It also maps each dbt source to the matching Dagster asset key using `config.meta`.

This source-to-asset mapping is **not** where the ingestion group name is configured. `sources.yml` links each dbt source to its matching Raw Dagster asset key; the Python asset decorators assign those Raw assets to `databricks_ingestion`. Separately, `dbt_project.yml` assigns dbt models and snapshots to `foodorder_dbt`.

Example pattern for customers:

```yaml
version: 2

sources:
  - name: raw_foodorder
    description: Neon PostgreSQL tables replicated into Databricks Raw by Lakeflow Connect.
    database: food_order
    schema: raw
    tables:
      - name: customers
        description: Current-state customer records.
        config:
          meta:
            dagster:
              asset_key:
                - raw_foodorder
                - customers
```

Repeat the same metadata pattern for `restaurants`, `food_items`, and `orders`, using a unique key for each table:

```yaml
asset_key: [raw_foodorder, restaurants]
asset_key: [raw_foodorder, food_items]
asset_key: [raw_foodorder, orders]
```

These values must match the asset keys emitted by your Raw table assets. Do **not** map all four source tables to the same key: Dagster will detect duplicate asset keys and fail to load the definitions.

For the dbt version used in this project, keep the Dagster mapping inside `config.meta`. The earlier top-level `meta` placement produced a dbt deprecation warning and was corrected.

### 5.2 Use `source()` for Raw inputs

Bronze models read the replicated Raw tables through the source declaration:

```sql
select *
from {{ source('raw_foodorder', 'customers') }}
```

This tells dbt that the input is an external source, not another dbt model. The corresponding source metadata tells Dagster which external asset represents it.

### 5.3 Use `ref()` between dbt models

Use `ref()` so dbt can build the dependency graph and Dagster can derive model lineage from the manifest.

Examples:

```sql
-- Silver model reading its upstream dbt model
select *
from {{ ref('br_customers') }}
```

```sql
-- Gold dimension reading Silver/snapshot output
select *
from {{ ref('stg_food_items') }}
```

Do not replace dbt `ref()` calls with hard-coded relation names when a relation is another dbt model. `ref()` creates the dependency that allows Dagster to order the assets.

### 5.4 Silver incremental models

The Silver staging models use incremental materialization and the project's merge strategy. Keep each model's unique key, update cursor, and incremental filter consistent with the source data. For example, `stg_customers` should use the customer key and the source's `updated_at` cursor if those are the configured fields in the model.

A `QUALIFY ROW_NUMBER()` or equivalent deduplication step may be used when the incoming records can contain more than one row per business key. It selects one winning row; it does not preserve every intermediate source change.

### 5.5 Customer SCD Type 2 snapshot

The customer snapshot is a separate dbt resource under `snapshots/`. It records changes visible to dbt when the snapshot executes and produces validity columns such as `dbt_valid_from` and `dbt_valid_to`.

Important limitation: if Raw ingestion only keeps the latest state, and a customer changes multiple times between snapshot runs, the snapshot cannot reconstruct the intermediate states that were overwritten upstream. To preserve every change, the ingestion design must provide append-only CDC/history rather than only current-state SCD Type 1 data.

### 5.6 Surrogate-key registry macro

The project uses a custom dbt operation named:

```text
sync_all_surrogate_key_registries
```

It must run after the required Silver/snapshot inputs are ready and before Gold models that rely on the assigned integer surrogate keys are built.

### 5.7 Tests and the date dimension singular test

Schema/property YAML tests validate things such as `not_null`, `unique`, and accepted values. SQL transformations clean data; tests report whether the transformed data meets the rules.

A dbt singular test must return **failing rows only**. A successful test returns zero rows. The current date dimension test expects 1,827 days from 2024-01-01 through 2028-12-31 inclusive:

```sql
WITH date_count AS (
    SELECT COUNT(*) AS actual_count
    FROM {{ ref('dim_date') }}
),

date_validation AS (
    SELECT
        actual_count,
        1827 AS expected_count
    FROM date_count
)

SELECT
    actual_count,
    expected_count
FROM date_validation
WHERE actual_count != expected_count
```

Do not return a `PASS` row from a singular dbt test. A query that returns one row with `test_status = 'PASS'` is useful as a Databricks SQL inspection query, but dbt interprets every returned row as a test failure.

Avoid extra closing parentheses between CTEs. The correct structure is `WITH cte_one AS (...), cte_two AS (...) SELECT ...`.

---

## 6. Environment variables

The Dagster process previously loaded these variables from `.env`:

```dotenv
NEON_DATABASE_URL=...
DATABRICKS_HOST=...
DATABRICKS_TOKEN=...
DATABRICKS_INGESTION_JOB_ID=999796151557878
DATABRICKS_CATALOG=food_order
DATABRICKS_RAW_SCHEMA=raw
DATABRICKS_HTTP_PATH=...
DBT_PROFILES_DIR=...
```

Notes:

- These are variable names, not values to copy blindly. Fill in your own current connection details.
- Never commit `.env` or tokens to Git.
- `DATABRICKS_INGESTION_JOB_ID` should point to the Job that runs the existing Lakeflow Connect pipeline.
- Keep the dbt profile's host/token/catalog/schema configuration aligned with the same environment variables.
- If the Databricks Job is recreated, update the Job ID in `.env`.

---

## 7. Commands — development and validation

Commands below assume Windows PowerShell, the project root `Food_Order_Project`, and a `uv`-managed virtual environment.

### 7.1 Open the project and activate the environment

```powershell
cd D:\Data-Engineering-Projects\Food_Order_Project
.venv\Scripts\Activate.ps1
```

If the virtual environment has not been created/synced yet:

```powershell
uv sync
```

### 7.2 Validate dbt before starting Dagster

Run from the dbt project directory:

```powershell
cd .\dbt_foodorder
uv run dbt debug
uv run dbt parse --no-partial-parse --show-all-deprecations
uv run dbt compile
```

What each command does:

| Command | Purpose |
|---|---|
| `dbt debug` | Checks profile configuration and connectivity. |
| `dbt parse` | Parses project configuration, models, sources, tests, snapshots, and macros. It does not build tables. |
| `dbt compile` | Compiles SQL and validates references/selectors. It does not materialize models. |

### 7.3 Run the dbt layers manually (without Dagster)

Use these commands when developing or debugging one layer directly. Run them from `dbt_foodorder` after validating the profile.

```powershell
# Bronze models and their selected tests
uv run dbt build --select path:models/bronze

# Quarantine models and their selected tests
uv run dbt build --select path:models/quarantine

# Silver staging models and their selected tests
uv run dbt build --select path:models/silver

# Customer snapshot
uv run dbt snapshot

# Synchronize integer surrogate-key registries
uv run dbt run-operation sync_all_surrogate_key_registries

# Gold models and their selected tests
uv run dbt build --select path:models/gold
```

Run the steps in this order because Gold depends on upstream layers, the snapshot, and the registry operation.

Useful targeted commands:

```powershell
# Run only a specific model
uv run dbt run --select stg_food_items

# Test one model and its configured tests
uv run dbt test --select stg_food_items

# Run only the singular date-count test
uv run dbt test --select dim_date_row_count

# Display dbt's parsed resources
uv run dbt ls
```

Use `dbt build` for a selected layer when you want models and their applicable tests together. Use `dbt run` when you only want to materialize models, and `dbt test` when you only want to execute tests.

### 7.4 Start Dagster locally

From the project root:

```powershell
uv run dg dev -w dagster/workspace.yaml
```

The older command also worked in the project but emitted a deprecation/supersession warning:

```powershell
uv run dagster dev -w dagster/workspace.yaml
```

Open the local Dagster UI at:

```text
http://127.0.0.1:3000
```

### 7.5 Optional: persist Dagster run history between local sessions

The earlier local run used a temporary Dagster home directory that is removed when the development process exits. To keep local Dagster state between restarts, configure a persistent `DAGSTER_HOME` directory before starting Dagster. Example PowerShell session:

```powershell
New-Item -ItemType Directory -Force .dagster_home | Out-Null
$env:DAGSTER_HOME = (Resolve-Path .dagster_home).Path
uv run dg dev -w dagster/workspace.yaml
```

Keep `.dagster_home` out of Git if it contains local instance state. This is optional for a local development setup.

---

## 8. Which Dagster run should I use?

There are three ways to launch the assets. They are related, but the launch interfaces are not literally the same Dagster job.

| Launch method | What it selects/does | Starts a new Databricks ingestion? |
|---|---|---|
| **Lineage → Materialize all** | Ad-hoc materialization of all assets selected in the lineage view. Check that both `databricks_ingestion` and `foodorder_dbt` groups are included. | Yes, when the ingestion asset is included in the selection. |
| **Jobs → `foodorder_pipeline_job`** | Runs the saved full-pipeline job defined in `jobs/foodorder_pipeline.py`; the current definition uses `AssetSelection.all()`. | Yes. |
| **Jobs → `dbt_reprocess_from_existing_raw_job`** | Runs the saved dbt-only job defined in `jobs/dbt_reprocess_job.py`, selecting the dbt layer definitions against existing Raw data. | No. |

The two group names in the lineage view have different configuration locations:

- `foodorder_dbt` comes from `+meta: dagster: group: foodorder_dbt` in `dbt_project.yml` and applies to dbt models/snapshots.
- `databricks_ingestion` comes from `group_name="databricks_ingestion"` in the Python ingestion/Raw asset definitions (`source_assets.py`, `raw_landing_assets.py`, and `raw_table_assets.py`). It is explicitly assigned by this project; it is not automatically generated by Dagster.

The job definitions are kept in two separate files:

```text
dagster/foodorder_dagster/jobs/
├── foodorder_pipeline.py       # foodorder_pipeline_job
└── dbt_reprocess_job.py        # dbt_reprocess_from_existing_raw_job
```

Both are registered in `dagster/foodorder_dagster/definitions.py` in the `jobs=[foodorder_pipeline_job, dbt_reprocess_job]` list.

Recommended usage:

- For a new source ingestion followed by all transformations, launch **Jobs → `foodorder_pipeline_job`**.
- To reprocess transformations after changing dbt SQL/configuration while leaving Raw unchanged, launch **Jobs → `dbt_reprocess_from_existing_raw_job`**.
- To debug one model or one layer, use a targeted dbt CLI command or select the specific Dagster assets and inspect the launch selection.

`Materialize all` launches an ad-hoc asset materialization (often displayed under an internal asset-job name); it does not literally launch the saved job named `foodorder_pipeline_job`. The two can target the same asset definitions when the same full selection is included.

### Why a downstream asset may show materialized while an upstream one is running

The global lineage page shows each asset's latest event independently. A Gold asset may still display a previous successful materialization while a new run is currently rebuilding its Silver upstream model. Check the run ID and event timestamp, not just the green/materialized label on the graph, to determine whether the Gold asset belongs to the current run.

---

## 9. How to work on the project after the first build

### When changing dbt SQL

1. Edit the relevant `.sql` model or YAML test.
2. Run `dbt parse` and `dbt compile` if project configuration or references changed.
3. Run the specific layer or model directly with dbt while debugging.
4. If the change is correct, start Dagster and run **Jobs → `dbt_reprocess_from_existing_raw_job`** (defined in `jobs/dbt_reprocess_job.py`) to rebuild the dbt pipeline without re-ingesting Neon.
5. Review materializations, tests, and asset checks in Dagster.

### When changing the ingestion pipeline

1. Update/test the Lakeflow Connect pipeline in Databricks.
2. Confirm the Databricks Job still points to the correct pipeline.
3. Update `.env` if the Job ID changed.
4. Run **Jobs → `foodorder_pipeline_job`** (defined in `jobs/foodorder_pipeline.py`) so Dagster triggers ingestion before downstream transformations.
5. Verify the Databricks Job result and Raw tables.

### When changing Dagster code

1. Edit the resource, asset, check, job, or definitions file involved.
2. Restart/reload the Dagster code location if the UI does not reflect code changes.
3. Check the Dagster server terminal for import/definition errors.
4. Run the smallest appropriate asset/job first; then run the full pipeline.

---

## 10. Troubleshooting notes from this project

### A. `fqn:*` unexpectedly appears in a dbt command

Earlier, one large `@dbt_assets` definition executed several manually selected dbt commands with `context=context`. Dagster appended its default selection `fqn:*` because a dbt subsetted execution was not being performed. This caused a Bronze command to build all dbt models.

**Fix:** use separate `@dbt_assets` definitions with selectors such as `path:models/bronze`, `path:models/silver`, and `path:models/gold`. Keep the context-aware command inside each matching definition:

```python
yield from dbt.cli(["build"], context=context).stream()
```

Check the actual command in the Dagster logs. A Bronze step should show a Bronze selector, not an extra `fqn:*` that selects the entire project.

### B. Duplicate Dagster asset keys for dbt sources

Each Raw source table needs a distinct Dagster asset key. Do not map customers, restaurants, food items, and orders to one shared key. The source metadata and Raw source asset definitions must agree exactly.

### C. dbt source `meta` deprecation warning

For this project's dbt version, put Dagster source metadata beneath `config.meta`, not at the old top-level `meta` location.

### D. Singular test says it failed even though it displays `PASS`

A dbt singular test passes only when its query returns zero rows. Do not return a row with a text status of `PASS`; filter to only invalid rows.

### E. SQL parse error near `)` in the date-count test

Check the CTE separators and parentheses. This is correct:

```sql
WITH date_count AS (...),
date_validation AS (...)
SELECT ...
```

Do not leave an extra `)` before the comma introducing the next CTE.

### F. `dbt parse` or `compile` succeeds but models are not built

That is expected. `parse` and `compile` validate project structure/SQL; use `dbt run`, `dbt build`, or Dagster materialization to execute models.

### G. Dagster starts but cannot find the dbt manifest

Run `dbt parse` or `dbt compile` from the correct `dbt_foodorder` project first. Check that `dbt_resource.py` points to the same project directory and its `target/manifest.json`.

### H. Snapshot history does not show every source change

A snapshot only sees source states available when it runs. If upstream ingestion overwrites prior states and no CDC history is retained, intermediate updates cannot be reconstructed by a later snapshot.

---

## 11. Final rebuild checklist

### Source and Databricks

- [ ] Neon source tables exist.
- [ ] Lakeflow Connect pipeline is configured and succeeds in Databricks.
- [ ] Databricks Job runs the correct Lakeflow pipeline.
- [ ] Job ID and credentials are in local `.env`, not committed to Git.
- [ ] The four Raw destination tables exist in `food_order.raw`.

### dbt

- [ ] `dbt debug` passes.
- [ ] `dbt parse --no-partial-parse --show-all-deprecations` passes without unexpected warnings.
- [ ] `dbt compile` passes.
- [ ] `sources.yml` maps each Raw source to a unique Dagster asset key under `config.meta`.
- [ ] Bronze uses `source()` for Raw tables.
- [ ] Downstream dbt models use `ref()` for dbt dependencies.
- [ ] Silver incremental models have correct unique keys and update logic.
- [ ] Customer snapshot is configured and its source history limitations are understood.
- [ ] Surrogate-key registry macro runs before Gold.
- [ ] Singular tests return failure rows only.
- [ ] `dbt_project.yml` defines the `foodorder_dbt` Dagster group for models and snapshots.
- [ ] Folder-level materializations, Delta format, schemas, and incremental merge settings match the real model folders and intended design.
- [ ] Bronze materialization (view or table) matches the intended project design.

### Dagster

- [ ] `dbt_resource.py` points to the correct dbt project and manifest.
- [ ] `databricks_resource.py` starts and monitors the correct Databricks Job.
- [ ] Ingestion, Raw landing, and four Raw source assets are registered.
- [ ] Ingestion and Raw-lineage Python assets use `group_name="databricks_ingestion"`.
- [ ] dbt models and snapshots use `foodorder_dbt` from `dbt_project.yml` Dagster metadata.
- [ ] Ingestion group assignment is kept in Python; dbt group assignment is kept in YAML.
- [ ] Ingestion asset check is registered.
- [ ] Bronze, Quarantine, Silver, Snapshot, and Gold are separate dbt asset definitions.
- [ ] `foodorder_pipeline_job` in `jobs/foodorder_pipeline.py` selects all required assets.
- [ ] `dbt_reprocess_from_existing_raw_job` in `jobs/dbt_reprocess_job.py` selects only dbt assets and excludes ingestion.
- [ ] Both jobs are imported and registered in `definitions.py`.
- [ ] `definitions.py` loads without duplicate asset keys or missing imports.
- [ ] Full Dagster run succeeds.
- [ ] Expected assets materialize and critical checks pass.

---

## 12. The short command cheat sheet

```powershell
# From Food_Order_Project root
.venv\Scripts\Activate.ps1

# Validate dbt (run inside dbt_foodorder)
cd .\dbt_foodorder
uv run dbt debug
uv run dbt parse --no-partial-parse --show-all-deprecations
uv run dbt compile

# Start Dagster (from Food_Order_Project root)
cd ..
uv run dg dev -w dagster/workspace.yaml
```

| Situation | What to run |
|---|---|
| First-time environment setup | `uv sync` |
| Validate Databricks dbt connection | `dbt debug` |
| Validate dbt project configuration | `dbt parse --no-partial-parse --show-all-deprecations` |
| Compile SQL without building tables | `dbt compile` |
| Debug one dbt model | `dbt run --select <model_name>` |
| Run a layer plus its tests directly | `dbt build --select path:models/<layer>` |
| Run customer history capture directly | `dbt snapshot` |
| Synchronize integer key registries directly | `dbt run-operation sync_all_surrogate_key_registries` |
| Run the full end-to-end pipeline | Dagster `foodorder_pipeline_job` |
| Re-run dbt against existing Raw data | Dagster `dbt_reprocess_from_existing_raw_job` |
| Run Dagster locally | `uv run dg dev -w dagster/workspace.yaml` |

**The key habit:** make dbt work first on its own, then let Dagster orchestrate the same dbt project. Dagster should coordinate the pipeline; dbt should own the SQL transformations, dependencies, snapshots, and data tests.
