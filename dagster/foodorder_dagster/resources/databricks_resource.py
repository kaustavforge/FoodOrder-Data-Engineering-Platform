"""Trigger and monitor the existing Databricks Job for Neon-to-Raw ingestion."""

from __future__ import annotations

import time
from typing import Any

from dagster import ConfigurableResource, EnvVar


class DatabricksResource(ConfigurableResource):
    """Runs the pre-created Databricks Job and waits for its terminal status.

    The Databricks Job must contain a Pipeline task pointing to the existing
    Lakeflow Connect pipeline that ingests Neon into the Raw schema.
    """

    host: str = EnvVar("DATABRICKS_HOST")
    token: str = EnvVar("DATABRICKS_TOKEN")
    ingestion_job_id: str = EnvVar("DATABRICKS_INGESTION_JOB_ID")
    timeout_minutes: int = 180
    poll_seconds: int = 15

    @staticmethod
    def _enum_value(value: Any) -> str:
        if value is None:
            return "UNKNOWN"
        raw = getattr(value, "value", value)
        return str(raw).upper().split(".")[-1]

    def run_ingestion_job(self) -> dict[str, Any]:
        """Trigger the configured Job and return only after SUCCESS."""
        from databricks.sdk import WorkspaceClient
        # The SDK still exposes the legacy result_state alongside the newer
        # status field. Support both response shapes for forward compatibility.

        try:
            job_id = int(self.ingestion_job_id)
        except (TypeError, ValueError) as exc:
            raise RuntimeError(
                "DATABRICKS_INGESTION_JOB_ID must contain the numeric Job ID "
                "from the FoodOrder_Neon_Raw_Ingestion Job details page."
            ) from exc

        workspace = WorkspaceClient(host=self.host, token=self.token)
        triggered = workspace.jobs.run_now(job_id=job_id)
        run_id = triggered.run_id
        if run_id is None:
            raise RuntimeError(
                f"Databricks did not return a run_id for Job {job_id}."
            )

        terminal_states = {"TERMINATED", "SKIPPED", "INTERNAL_ERROR"}
        deadline = time.monotonic() + self.timeout_minutes * 60

        while time.monotonic() < deadline:
            run = workspace.jobs.get_run(run_id=run_id)

            # Jobs API v2 currently exposes `status.state` and
            # `status.termination_details.code`. Older SDK/API response
            # fields (`state.life_cycle_state` and `state.result_state`)
            # are still read as a compatibility fallback.
            legacy_state = getattr(run, "state", None)
            current_status = getattr(run, "status", None)

            lifecycle = (
                getattr(legacy_state, "life_cycle_state", None)
                or getattr(current_status, "state", None)
            )
            termination = getattr(current_status, "termination_details", None)
            result = (
                getattr(legacy_state, "result_state", None)
                or getattr(termination, "code", None)
            )

            lifecycle_text = self._enum_value(lifecycle)
            result_text = self._enum_value(result)

            if lifecycle_text in terminal_states:
                if result_text == "SUCCESS":
                    return {
                        "job_id": job_id,
                        "run_id": run_id,
                        "life_cycle_state": lifecycle_text,
                        "result_state": result_text,
                        "ingestion_ready": True,
                    }

                raise RuntimeError(
                    "Databricks ingestion Job did not succeed: "
                    f"job_id={job_id}, run_id={run_id}, "
                    f"life_cycle_state={lifecycle_text}, "
                    f"result_state={result_text}. Check the Databricks Job run."
                )

            time.sleep(max(1, self.poll_seconds))

        raise TimeoutError(
            f"Timed out waiting for Databricks Job {job_id}, run {run_id}, "
            f"after {self.timeout_minutes} minutes."
        )
