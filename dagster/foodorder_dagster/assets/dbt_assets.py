"""Expose dbt layers as separate Dagster asset definitions."""

from dagster import AssetExecutionContext
from dagster_dbt import DbtCliResource, dbt_assets

from foodorder_dagster.resources.dbt_resource import dbt_project


# ---------------------------------------------------------
# 1. Bronze
# ---------------------------------------------------------
@dbt_assets(
    manifest=dbt_project.manifest_path,
    project=dbt_project,
    select="path:models/bronze",
)
def foodorder_bronze_assets(
    context: AssetExecutionContext,
    dbt: DbtCliResource,
):
    context.log.info("Building and testing Bronze models.")
    yield from dbt.cli(["build"], context=context).stream()


# ---------------------------------------------------------
# 2. Quarantine
# ---------------------------------------------------------
@dbt_assets(
    manifest=dbt_project.manifest_path,
    project=dbt_project,
    select="path:models/quarantine",
)
def foodorder_quarantine_assets(
    context: AssetExecutionContext,
    dbt: DbtCliResource,
):
    context.log.info("Building and testing Quarantine models.")
    yield from dbt.cli(["build"], context=context).stream()


# ---------------------------------------------------------
# 3. Silver
# ---------------------------------------------------------
@dbt_assets(
    manifest=dbt_project.manifest_path,
    project=dbt_project,
    select="path:models/silver",
)
def foodorder_silver_assets(
    context: AssetExecutionContext,
    dbt: DbtCliResource,
):
    context.log.info("Building and testing Silver staging models.")
    yield from dbt.cli(["build"], context=context).stream()


# ---------------------------------------------------------
# 4. Customer SCD Type 2 snapshot
# ---------------------------------------------------------
@dbt_assets(
    manifest=dbt_project.manifest_path,
    project=dbt_project,
    select="resource_type:snapshot",
)
def foodorder_snapshot_assets(
    context: AssetExecutionContext,
    dbt: DbtCliResource,
):
    context.log.info("Building and testing customer snapshots.")
    yield from dbt.cli(["build"], context=context).stream()


# ---------------------------------------------------------
# 5. Gold
# ---------------------------------------------------------
@dbt_assets(
    manifest=dbt_project.manifest_path,
    project=dbt_project,
    select="path:models/gold",
)
def foodorder_gold_assets(
    context: AssetExecutionContext,
    dbt: DbtCliResource,
):
    context.log.info("Synchronizing surrogate-key registries.")
    dbt.cli(["run-operation", "sync_all_surrogate_key_registries"]).wait()
    context.log.info("Surrogate-key registries synchronized.")
    context.log.info("Building and testing Gold models.")
    yield from dbt.cli(["build"], context=context).stream()
