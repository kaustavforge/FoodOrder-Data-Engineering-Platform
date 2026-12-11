"""Apply the supplied existing-order status updates to Neon."""

from __future__ import annotations

import argparse
from pathlib import Path

import psycopg

from data_project_setup.config import CHANGE_BATCH_DIR
from data_project_setup.neon import LoadStats, apply_order_status_updates
from data_project_setup.scripts.change_batch_utils import apply_change_batch

DEFAULT_BATCH = CHANGE_BATCH_DIR / "orders" / "order_status_updates.csv"


def _apply(
    connection: psycopg.Connection,
    records: list[dict[str, object]],
) -> LoadStats:
    return apply_order_status_updates(connection, records)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--file",
        default=str(DEFAULT_BATCH),
        help="Order status CSV (defaults to the supplied status-update batch).",
    )
    args = parser.parse_args()
    return apply_change_batch(
        Path(args.file), "orders", "Order status", _apply
    )


if __name__ == "__main__":
    raise SystemExit(main())
