"""Standalone Neon database verification entry point."""

from __future__ import annotations

import argparse

import psycopg

from data_project_setup.common.validation import read_datasets
from data_project_setup.config import SEED_DATA_DIR
from data_project_setup.neon import get_connection
from data_project_setup.verify_data import print_report, verify_database


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--reconcile-seed",
        action="store_true",
        help="Compare database primary keys to the supplied seed CSV keys.",
    )
    args = parser.parse_args()
    try:
        source = read_datasets(SEED_DATA_DIR) if args.reconcile_seed else None
        with get_connection() as connection:
            report = verify_database(connection, source)
    except (FileNotFoundError, RuntimeError, ValueError, psycopg.Error) as exc:
        print(f"Neon verification could not complete: {exc}")
        return 1
    print_report(report)
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
