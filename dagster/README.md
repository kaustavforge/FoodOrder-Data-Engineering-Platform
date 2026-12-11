# FoodOrder Dagster Orchestration

This folder is the Dagster code location for the existing FoodOrder project. It is designed to be extracted into the repository root, alongside `dbt_foodorder/`.

## Responsibilities

- Dagster triggers the existing Databricks Job `FoodOrder_Neon_Raw_Ingestion`.
- That Databricks Job contains the Pipeline task which runs the already-created Lakeflow Connect pipeline `food_order_ingestion`.
- Dagster waits until the Databricks Job run reaches a successful terminal state.
- Five layer-specific dbt asset definitions expose Bronze, Quarantine, Silver, snapshot, and Gold resources as Dagster assets.
- The daily Dagster schedule is 02:00 `Asia/Kolkata`. Enable it in the Dagster UI only after a successful manual run.

No Python JDBC ingestion is used. No Databricks Asset Bundles are required. The Databricks Python SDK is used to trigger the existing Databricks Job.

## 1. Expected repository layout

```text
Food_Order_Project/
├── .env                         # Copy values from dagster/.env.example
├── dbt_foodorder/
│   ├── dbt_project.yml
│   ├── models/
│   ├── macros/
│   ├── snapshots/
│   └── tests/
└── dagster/
    ├── workspace.yaml
    ├── requirements-dagster.txt
    └── foodorder_dagster/
        ├── definitions.py
        ├── assets/
        ├── checks/
        ├── jobs/
        ├── resources/
        └── schedules/
```

## 2. Install dependencies

Run from the repository root with the project's existing virtual environment active:

```powershell
uv add dagster dagster-webserver dagster-dbt databricks-sdk python-dotenv
```

Keep the existing `dbt-core` and `dbt-databricks` dependencies. This code uses the Databricks SDK directly; `dagster-databricks` is not required for the Jobs API call in this implementation.

Alternatively, install the listed Dagster dependencies with:

```powershell
uv pip install -r dagster/requirements-dagster.txt
```

## 3. Configure environment variables

Copy `dagster/.env.example` to `.env` in the repository root. Fill in:

- `DATABRICKS_HOST`: the Databricks workspace URL.
- `DATABRICKS_TOKEN`: a valid token for the identity that can run the Databricks Job and read its run status.
- `DATABRICKS_INGESTION_JOB_ID`: the numeric **Job ID** shown on the `FoodOrder_Neon_Raw_Ingestion` Job details page. Do not enter the Lakeflow Pipeline ID here.
- `DBT_PROJECT_DIR`: optional if the dbt project is not at `<repository-root>/dbt_foodorder`.
- `DBT_PROFILES_DIR`: directory containing the active `profiles.yml`. On Windows the usual default is `%USERPROFILE%\.dbt`.

Do not commit `.env` or real credentials. Confirm the Databricks Job's Run as identity has permission to run the existing ingestion pipeline and that the API identity can run the Job.

## 4. Connect dbt Raw sources to the Dagster ingestion asset

The existing dbt project is not included in this Dagster-only folder. In the existing `dbt_foodorder/models/sources/sources.yml`, add this metadata under **each of the four existing Raw source table entries** (`customers`, `restaurants`, `food_items`, `orders`):

```yaml
meta:
  dagster:
    asset_key:
      - raw_landing_batch
```

Keep your existing source name, catalog, schema, table names, freshness, and column definitions unchanged. Only add the `meta` block. The key must exactly match the Dagster asset key `raw_landing_batch` defined in `assets/raw_landing_assets.py`.

This creates the graph edge from the completed ingestion asset to dbt models that consume those sources. Check that `br_customers`, `br_restaurants`, `br_food_items`, and `br_orders` actually use the four source entries through `source()`.

## 5. Confirm the existing Databricks Job

The existing Job should be configured as:

- Job name: `FoodOrder_Neon_Raw_Ingestion`
- Task type: `Pipeline`
- Pipeline: the existing `food_order_ingestion` Lakeflow Connect pipeline
- Full refresh: unchecked for normal cursor-based incremental ingestion
- No separate Databricks recurring schedule if Dagster owns the schedule

Dagster triggers the Job with the Jobs API and waits for the Job run. A successful Job run is treated as the Raw ingestion completion checkpoint. The Job's Pipeline task must be configured to fail the Job when the pipeline update fails.

## 6. dbt execution sequence inside Dagster

Five `@dbt_assets` definitions separate Bronze, Quarantine, Silver, customer snapshots, and Gold. Each definition runs `dbt build` scoped to its selected assets, so materializing Gold no longer invokes the Bronze, Quarantine, and Silver commands as part of the same Dagster step. Use `foodorder_pipeline_job` or `dbt_reprocess_from_existing_raw_job` for the complete ordered execution.

1. `dbt build --select path:models/bronze`
2. `dbt build --select path:models/quarantine`
3. `dbt build --select path:models/silver`
4. `dbt build --select resource_type:snapshot`
5. `dbt run-operation sync_all_surrogate_key_registries`
6. `dbt build --select path:models/gold`

The order is intentional: dbt's `ref()` dependencies place Quarantine after Bronze, Silver after its upstreams, and the customer snapshot after `stg_customers`. Gold waits for its dbt parents, then the registry sync runs before the Gold build. `dbt build` runs selected models and their applicable tests.

The registry table/macro must use the same catalog/schema and relation names configured in your dbt project (the current project design expects `food_order.gold.surrogate_key_registry` and `food_order.silver.*`).

## 7. Start Dagster locally

From the repository root, with the virtual environment active:

```powershell
dagster dev -w dagster/workspace.yaml
```

Open the local Dagster UI URL printed in the terminal. Check that the code location loads and that the asset graph includes:

- `neon_lakeflow_ingestion`
- `raw_landing_batch`
- dbt models such as `br_customers`, `stg_customers`, `dim_customers`, `fact_orders`, and `obt_order_analytics`
- the customer snapshot asset

If dbt source edges are missing, verify the `meta.dagster.asset_key` entries in your existing `sources.yml` and reload the code location.

## 8. First manual run

1. Open **Jobs** in the Dagster UI.
2. Launch `foodorder_pipeline_job` manually.
3. Confirm `neon_lakeflow_ingestion` starts the Databricks Job.
4. Confirm `raw_landing_batch` materializes only after the Databricks Job succeeds.
5. Confirm dbt assets execute in the sequence listed above.
6. Inspect the dbt logs and the Databricks Job run before enabling the daily schedule.

For normal operation, use the full orchestration or dbt reprocess job so upstream layers and the customer snapshot are available before Gold. A manually selected Gold asset runs the registry synchronization before its selected Gold build, but does not automatically rebuild unrelated upstream assets.

The second job, `dbt_reprocess_from_existing_raw_job`, re-runs dbt transformations from already-ingested Raw data. It deliberately does not trigger Neon ingestion and is not a replay of every historical source change.

## 9. Schedule

`daily_foodorder_schedule` is configured for 02:00 Asia/Kolkata. Dagster schedules are not automatically enabled just because they are defined in code. Enable the schedule from the Dagster UI after the manual end-to-end run succeeds. Do not also enable a separate recurring Databricks Job schedule for the same ingestion.

## 10. Important limitations and operational notes

- This is a local development orchestration package. A running Dagster daemon/webserver or deployed Dagster instance is needed for schedules to execute.
- The Dagster asset graph shows individual dbt models because `dagster-dbt` reads the dbt manifest. Layer-specific dbt asset definitions use manifest selections; the Gold definition runs the registry macro before its selected Gold build. The registry macro is a dbt operation, so it is not itself a dbt model node in the manifest.
- The registry is persistent state. Do not drop/recreate it during normal runs. Registry writes should be serialized.
- The integer surrogate key macro/registry implementation must be tested against your actual Databricks SQL dialect and current registry schema before first production use. The Dagster code assumes the macro `sync_all_surrogate_key_registries` exists and succeeds.
- A current-state cursor/SCD Type 1 ingestion target and dbt snapshot preserve states observed at ingestion/snapshot times; they cannot reconstruct intermediate changes overwritten in Neon or Raw. Use append-only CDC/change history if every source change must be retained.
- `dim_date_row_count.sql` is selected with the Gold models by `dbt build`. It expects 1,827 rows for the date range 2024-01-01 through 2028-12-31 and returns a failing row only when the count differs.
- This package does not create or modify Databricks Jobs, Lakeflow pipelines, catalogs, schemas, or dbt models. It calls your existing Databricks Job and dbt project.
- No full-refresh is requested. The Databricks ingestion Job should run in its normal configured incremental mode.

## 11. Backfill guidance

There is intentionally no automatic full-refresh/backfill job in this package. A dbt full refresh can rebuild incremental models, but it does not restore source versions that were never retained, and rebuilding dimensions while a persistent surrogate-key registry/facts exist requires a deliberate key-migration plan. Create a backfill process only after defining the intended date range, source retention, snapshot semantics, and registry/fact restatement strategy.
