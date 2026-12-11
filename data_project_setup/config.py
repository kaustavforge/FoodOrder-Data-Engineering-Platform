"""Centralized paths and environment configuration for source database tasks."""

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIR = Path(__file__).resolve().parent
DDL_DIR = PACKAGE_DIR / "ddl"
DATASET_DIR = PACKAGE_DIR / "datasets"
SEED_DATA_DIR = DATASET_DIR / "seed"
CHANGE_BATCH_DIR = DATASET_DIR / "change_batches"
ENV_FILE = PROJECT_ROOT / ".env"
TARGET_DATABASE_NAME = "food_order_db"

load_dotenv(ENV_FILE)

_extract_dir = Path(os.environ.get("EXTRACT_OUTPUT_DIR", "artifacts/extracts"))
EXTRACT_OUTPUT_DIR = (
    _extract_dir if _extract_dir.is_absolute() else PROJECT_ROOT / _extract_dir
)


def get_database_url() -> str:
    """Return the configured Neon URL without logging or exposing its value."""
    database_url = os.environ.get("NEON_DATABASE_URL", "").strip()
    if not database_url:
        raise RuntimeError(
            f"NEON_DATABASE_URL is not set. Configure it in {ENV_FILE} or the environment."
        )
    return database_url
