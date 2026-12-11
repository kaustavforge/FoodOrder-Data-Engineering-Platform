"""Shared path and environment configuration for the FoodOrder Dagster code."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

PACKAGE_DIR = Path(__file__).resolve().parent
DAGSTER_DIR = PACKAGE_DIR.parent
PROJECT_ROOT = DAGSTER_DIR.parent

load_dotenv(PROJECT_ROOT / ".env", override=False)


# Resolve configurable project paths relative to the repository root.
def _resolve_path(value: str | None, fallback: Path) -> Path:
    candidate = Path(value).expanduser() if value else fallback
    if not candidate.is_absolute():
        candidate = PROJECT_ROOT / candidate
    return candidate.resolve()


DBT_PROJECT_DIR = _resolve_path(
    os.getenv("DBT_PROJECT_DIR"),
    PROJECT_ROOT / "dbt_foodorder",
)
DBT_PROFILES_DIR = _resolve_path(
    os.getenv("DBT_PROFILES_DIR"),
    Path.home() / ".dbt",
)

# Fail during code loading when dbt configuration points to missing files.
if not (DBT_PROJECT_DIR / "dbt_project.yml").is_file():
    raise FileNotFoundError(
        "Could not find dbt_project.yml at "
        f"{DBT_PROJECT_DIR}. Set DBT_PROJECT_DIR in the repository .env file."
    )

if not (DBT_PROFILES_DIR / "profiles.yml").is_file():
    raise FileNotFoundError(
        "Could not find profiles.yml at "
        f"{DBT_PROFILES_DIR}. Set DBT_PROFILES_DIR to the folder containing it."
    )
