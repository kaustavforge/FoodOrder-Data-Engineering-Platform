"""Apply the supplied Type 1 food-item changes to Neon."""

from __future__ import annotations

import argparse
from pathlib import Path

import psycopg

from data_project_setup.config import CHANGE_BATCH_DIR
from data_project_setup.neon import LoadStats, apply_type1_changes
from data_project_setup.scripts.change_batch_utils import apply_change_batch

DEFAULT_BATCH = (
    CHANGE_BATCH_DIR / "type1_food_items" / "food_items_type1_changes.csv"
)


def _apply(
    connection: psycopg.Connection,
    records: list[dict[str, object]],
) -> LoadStats:
    return apply_type1_changes(connection, "food_items", records)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--file",
        default=str(DEFAULT_BATCH),
        help="Food-item changes CSV (defaults to the supplied Type 1 batch).",
    )
    args = parser.parse_args()
    return apply_change_batch(
        Path(args.file), "food_items", "Food-item Type 1", _apply
    )


if __name__ == "__main__":
    raise SystemExit(main())
