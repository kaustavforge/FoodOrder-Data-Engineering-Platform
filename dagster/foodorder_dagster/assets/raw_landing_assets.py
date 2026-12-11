"""Represent the successful arrival of the Raw batch in Dagster lineage."""

import os
from typing import Any

from dagster import AssetExecutionContext, asset


# Mark the Raw landing batch available only after ingestion succeeds.
@asset(
    key="raw_landing_batch",
    group_name="databricks_ingestion",
    description=(
        "Lineage checkpoint indicating that the configured Databricks Job "
        "completed its Lakeflow Connect ingestion into the Raw schema."
    ),
)
def raw_landing_batch(
    context: AssetExecutionContext,
    neon_lakeflow_ingestion: dict[str, Any],
) -> dict[str, Any]:
    result = {
        **neon_lakeflow_ingestion,
        "destination": (
            f"{os.getenv('DATABRICKS_CATALOG', 'food_order')}."
            f"{os.getenv('DATABRICKS_RAW_SCHEMA', 'raw')}"
        ),
        "ingestion_ready": True,
    }
    context.add_output_metadata(result)
    return result
