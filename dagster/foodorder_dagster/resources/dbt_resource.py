"""dbt project and CLI resource configuration."""

import os

from dagster_dbt import DbtCliResource, DbtProject

from foodorder_dagster.config import DBT_PROFILES_DIR, DBT_PROJECT_DIR


dbt_project = DbtProject(
    project_dir=DBT_PROJECT_DIR,
    profiles_dir=DBT_PROFILES_DIR,
    target=os.getenv("DBT_TARGET") or None,
)

# In local development Dagster refreshes the dbt manifest so new models,
# snapshots, tests, and dependency changes are reflected in the asset graph.
dbt_project.prepare_if_dev()


def build_dbt_resource() -> DbtCliResource:
    """Create a CLI resource pointed at the existing FoodOrder dbt project."""
    return DbtCliResource(project_dir=dbt_project)
