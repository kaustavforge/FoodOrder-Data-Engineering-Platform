"""Full end-to-end FoodOrder asset job."""

from dagster import AssetSelection, define_asset_job


# Include every asset so Dagster follows dependencies from ingestion through Gold.
foodorder_pipeline_job = define_asset_job(
    name="foodorder_pipeline_job",
    selection=AssetSelection.all(),
    description=(
        "Neon PostgreSQL -> existing Databricks ingestion Job -> Raw -> "
        "dbt Bronze -> Quarantine -> Silver -> customer snapshot -> "
        "integer surrogate-key registry -> Gold dimensions/fact/OBT/aggregates."
    ),
)
