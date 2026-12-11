"""Checks for the completed Databricks ingestion Job."""

from dagster import AssetCheckResult, asset_check

from foodorder_dagster.assets.raw_landing_assets import raw_landing_batch


# Validate that the upstream Databricks ingestion completed successfully.
@asset_check(
    asset=raw_landing_batch,
    description="Confirms the Databricks ingestion Job completed successfully.",
)
def lakeflow_update_succeeded(raw_landing_batch: dict) -> AssetCheckResult:
    result_state = str(raw_landing_batch.get("result_state", "UNKNOWN")).upper()
    passed = (
        result_state == "SUCCESS"
        and raw_landing_batch.get("ingestion_ready") is True
    )
    return AssetCheckResult(
        passed=passed,
        metadata={
            "job_id": raw_landing_batch.get("job_id", ""),
            "run_id": raw_landing_batch.get("run_id", ""),
            "result_state": result_state,
            "destination": raw_landing_batch.get("destination", ""),
        },
    )
