# Historical and change-test datasets

These files are intentionally separate from the initial seed state so you can run a controlled before/after test.

## Baseline

Start with `data_project_setup/datasets/seed/` and load it into Neon. Ingest it into Bronze, then run the initial dbt snapshot/build. Do not apply the change batches before the baseline snapshot exists.

## Change batches

| Folder/file | Purpose | Expected behaviour |
|---|---|---|
| `type2_customers/customers_scd2_changes.csv` | Three existing customers change city/state/segment | dbt customer snapshot creates historical versions; current dimension contains new version |
| `type1_restaurants/restaurants_type1_changes.csv` | One restaurant name/cuisine changes | Type 1 dimension updates in place; one row per restaurant natural key |
| `type1_food_items/food_items_type1_changes.csv` | One menu item description/category/price changes | Type 1 dimension updates; old facts retain order-time unit price |
| `orders/orders_after_customer_changes.csv` | Three orders after the customer changes | Fact joins to the new customer surrogate keys |
| `orders/order_status_updates.csv` | One existing PENDING order becomes CANCELLED | Incremental fact MERGE updates the existing order, without duplicate order_id |

## Commands

```powershell
uv run python -m data_project_setup.scripts.generate_data --orders 1000
uv run python -m data_project_setup.scripts.generate_change_batches
uv run python -m data_project_setup.load_data
# First Databricks Bronze ingestion and baseline dbt snapshot/build
uv run python -m data_project_setup.scripts.apply_customer_changes --confirm-baseline-snapshot
uv run python -m data_project_setup.scripts.apply_restaurant_changes
uv run python -m data_project_setup.scripts.apply_food_item_changes
uv run python -m data_project_setup.scripts.apply_new_orders
uv run python -m data_project_setup.scripts.apply_order_status_updates
# Then trigger the existing Databricks ingestion and Dagster pipeline.
```

The initial customer `updated_at` values are based on registration dates in 2024, before the 2025 baseline orders. The Type 2 change timestamps are in February 2026. The three new test orders are after those timestamps. This lets you test temporal surrogate-key resolution.

Each apply command targets only its default CSV and is safe to rerun. The new
orders are inserted only if their order IDs are absent; if an ID already exists,
its values must match the batch. Apply the batches in the listed order so the
new orders reference the updated source records.
