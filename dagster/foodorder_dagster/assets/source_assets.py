"""Trigger the existing Databricks Job that runs Lakeflow Connect."""

from typing import Any

from dagster import AssetExecutionContext, asset

from foodorder_dagster.resources.databricks_resource import DatabricksResource


# Start the existing Databricks Job and wait for its ingestion task to finish.
@asset(
    key="neon_lakeflow_ingestion",
    group_name="databricks_ingestion",
    description=(
        "Runs the existing Databricks Job whose Pipeline task triggers the "
        "Lakeflow Connect Neon PostgreSQL ingestion pipeline."
    ),
)
def neon_lakeflow_ingestion(
    context: AssetExecutionContext,
    databricks: DatabricksResource,
) -> dict[str, Any]:
    result = databricks.run_ingestion_job()
    context.add_output_metadata(result)
    context.log.info(
        "Neon-to-Raw ingestion completed: "
        f"Databricks Job {result['job_id']}, run {result['run_id']}"
    )
    return {"source": "Neon PostgreSQL via Lakeflow Connect", **result}
