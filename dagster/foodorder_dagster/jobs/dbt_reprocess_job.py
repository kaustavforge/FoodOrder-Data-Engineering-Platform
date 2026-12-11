"""Re-run dbt transformations against already-ingested Raw data."""

from dagster import AssetSelection, define_asset_job

from foodorder_dagster.assets.dbt_assets import (
    foodorder_bronze_assets,
    foodorder_gold_assets,
    foodorder_quarantine_assets,
    foodorder_silver_assets,
    foodorder_snapshot_assets,
)


# Re-run dbt transformations without triggering a new Raw ingestion.
dbt_reprocess_job = define_asset_job(
    name="dbt_reprocess_from_existing_raw_job",
    selection=AssetSelection.assets(
        foodorder_bronze_assets,
        foodorder_quarantine_assets,
        foodorder_silver_assets,
        foodorder_snapshot_assets,
        foodorder_gold_assets,
    ),
    description=(
        "Re-executes the configured dbt layer sequence using existing Raw data; "
        "does not trigger Neon ingestion and is not a full CDC replay."
    ),
)
