# FoodOrder Neon source database

This package uses the supplied DDL and CSVs. It does not generate datasets or
load seed rows automatically. Set `NEON_DATABASE_URL` in the repository `.env`
file before connecting; never commit that file.

## Setup and validation

```powershell
uv run python -m data_project_setup.setup_neon
uv run python -m data_project_setup.load_data --validate-only
uv run python -m data_project_setup.load_data
uv run python -m data_project_setup.verify_data
uv run python -m data_project_setup.scripts.verify_neon
```

`setup_neon` applies numbered DDL in numeric order and stops if similarly named
source tables exist outside `raw` or existing `raw` tables do not match the
supplied column definitions. Seed loading validates all four files before
insertion and uses insert-only conflict handling.

## Explicit data generation and change application

The generators refuse to replace existing CSVs unless `--overwrite` is
provided. The supplied datasets are retained by default.

```powershell
uv run python -m data_project_setup.scripts.generate_data --orders 1000
uv run python -m data_project_setup.scripts.generate_change_batches
uv run python -m data_project_setup.scripts.apply_customer_changes --confirm-baseline-snapshot
uv run python -m data_project_setup.scripts.apply_restaurant_changes
uv run python -m data_project_setup.scripts.apply_food_item_changes
uv run python -m data_project_setup.scripts.apply_new_orders
uv run python -m data_project_setup.scripts.apply_order_status_updates
```

Customer changes require the operator to confirm that the baseline dbt snapshot
has already been created. They update only newer current-state records so dbt
can observe the Type 2 changes in subsequent snapshots. Apply the remaining
batches in the order shown: new orders reference the changed customer, restaurant,
and food-item data. Re-running these commands is safe: Type 1 and status updates
use `updated_at`, while new-order inserts accept existing rows only when their
values match the batch. These commands update Neon only; run the existing
Databricks ingestion and Dagster pipeline separately.

## Extraction

```powershell
uv run python -m data_project_setup.scripts.extract_neon --batch-id my_batch
```

Extraction writes `entity/YYYY-MM-DD/entity.csv` beneath
`EXTRACT_OUTPUT_DIR` (default: `artifacts/extracts`). Use `--since` with an ISO
timestamp for `updated_at`-based incremental extraction. A batch ID labels the
run; it is not a source filter because the DDL has no batch-ID column.
