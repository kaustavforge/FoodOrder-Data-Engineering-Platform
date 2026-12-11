"""Individual Raw table assets produced by the Lakeflow ingestion batch."""

from typing import Any

from dagster import MaterializeResult, asset


# Attach common ingestion metadata to each Raw table materialization.
def _raw_table_result(
    table_name: str,
    raw_landing_batch: dict[str, Any],
) -> MaterializeResult:
    return MaterializeResult(
        metadata={
            "databricks_relation": (
                f"{raw_landing_batch['destination']}.{table_name}"
            ),
            "ingestion_job_id": raw_landing_batch["job_id"],
            "ingestion_run_id": raw_landing_batch["run_id"],
        }
    )


# Each table asset depends on the successful shared ingestion batch.
@asset(
    key=["raw_foodorder", "customers"],
    group_name="databricks_ingestion",
    description="Raw customer table populated by Lakeflow Connect.",
)
def raw_customers_table(
    raw_landing_batch: dict[str, Any],
) -> MaterializeResult:
    return _raw_table_result("customers", raw_landing_batch)


@asset(
    key=["raw_foodorder", "restaurants"],
    group_name="databricks_ingestion",
    description="Raw restaurant table populated by Lakeflow Connect.",
)
def raw_restaurants_table(
    raw_landing_batch: dict[str, Any],
) -> MaterializeResult:
    return _raw_table_result("restaurants", raw_landing_batch)


@asset(
    key=["raw_foodorder", "food_items"],
    group_name="databricks_ingestion",
    description="Raw food item table populated by Lakeflow Connect.",
)
def raw_food_items_table(
    raw_landing_batch: dict[str, Any],
) -> MaterializeResult:
    return _raw_table_result("food_items", raw_landing_batch)


@asset(
    key=["raw_foodorder", "orders"],
    group_name="databricks_ingestion",
    description="Raw order table populated by Lakeflow Connect.",
)
def raw_orders_table(
    raw_landing_batch: dict[str, Any],
) -> MaterializeResult:
    return _raw_table_result("orders", raw_landing_batch)
