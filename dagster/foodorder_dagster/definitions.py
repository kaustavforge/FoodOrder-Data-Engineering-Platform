"""Dagster Definitions entry point for the FoodOrder code location."""

from dagster import Definitions

from foodorder_dagster.assets.dbt_assets import (
    foodorder_bronze_assets,
    foodorder_gold_assets,
    foodorder_quarantine_assets,
    foodorder_silver_assets,
    foodorder_snapshot_assets,
)
from foodorder_dagster.assets.raw_landing_assets import raw_landing_batch
from foodorder_dagster.assets.raw_table_assets import (
    raw_customers_table,
    raw_food_items_table,
    raw_orders_table,
    raw_restaurants_table,
)
from foodorder_dagster.assets.source_assets import neon_lakeflow_ingestion
from foodorder_dagster.checks.pipeline_checks import lakeflow_update_succeeded
from foodorder_dagster.jobs.dbt_reprocess_job import dbt_reprocess_job
from foodorder_dagster.jobs.foodorder_pipeline import foodorder_pipeline_job
from foodorder_dagster.resources.databricks_resource import DatabricksResource
from foodorder_dagster.resources.dbt_resource import build_dbt_resource
from foodorder_dagster.schedules.daily_schedule import daily_foodorder_schedule


# Collect every asset, check, job, schedule, and resource for this code location.
defs = Definitions(
    assets=[
        neon_lakeflow_ingestion,
        raw_landing_batch,
        raw_customers_table,
        raw_restaurants_table,
        raw_food_items_table,
        raw_orders_table,
        foodorder_bronze_assets,
        foodorder_quarantine_assets,
        foodorder_silver_assets,
        foodorder_snapshot_assets,
        foodorder_gold_assets,
    ],
    asset_checks=[lakeflow_update_succeeded],
    jobs=[foodorder_pipeline_job, dbt_reprocess_job],
    schedules=[daily_foodorder_schedule],
    resources={
        "databricks": DatabricksResource(),
        "dbt": build_dbt_resource(),
    },
)
