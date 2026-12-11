"""Dagster code location for the FoodOrder data platform."""

from pathlib import Path
from dotenv import load_dotenv

# Load the repository-level .env before Definitions and resources are imported.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=False)
