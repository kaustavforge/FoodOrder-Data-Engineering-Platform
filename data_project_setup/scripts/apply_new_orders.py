"""Insert the supplied new-order change batch into Neon."""

from __future__ import annotations

import argparse
from pathlib import Path

import psycopg

from data_project_setup.config import CHANGE_BATCH_DIR
from data_project_setup.neon import LoadStats, insert_change_records
from data_project_setup.scripts.change_batch_utils import apply_change_batch

DEFAULT_BATCH = CHANGE_BATCH_DIR / "orders" / "orders_after_customer_changes.csv"


def _apply(
    connection: psycopg.Connection,
    records: list[dict[str, object]],
) -> LoadStats:
    return insert_change_records(connection, "orders", records)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--file",
        default=str(DEFAULT_BATCH),
        help="New orders CSV (defaults to the supplied order change batch).",
    )
    args = parser.parse_args()
    return apply_change_batch(Path(args.file), "orders", "New order", _apply)


if __name__ == "__main__":
    raise SystemExit(main())
