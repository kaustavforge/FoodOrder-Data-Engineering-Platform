"""Validate and insert the supplied seed CSV files without overwriting rows."""

from __future__ import annotations

import argparse
from collections.abc import Mapping

import psycopg
import pandas as pd

from data_project_setup.common.schemas import SUPPORTED_TABLES
from data_project_setup.common.validation import (
    DatasetValidationError,
    ValidationIssue,
    prepare_records,
    print_validation_issues,
    read_datasets,
    rejected_row_count,
    validate_datasets,
)
from data_project_setup.config import SEED_DATA_DIR
from data_project_setup.neon import LoadStats, get_connection, insert_seed_data


def _print_load_report(
    datasets: Mapping[str, pd.DataFrame],
    results: Mapping[str, LoadStats] | None = None,
    rejected: Mapping[str, int] | None = None,
) -> None:
    print("| Table | CSV rows | Inserted | Already existed | Rejected |")
    print("|---|---:|---:|---:|---:|")
    for table in SUPPORTED_TABLES:
        frame = datasets.get(table)
        row_count = len(frame) if frame is not None else 0
        stats = (results or {}).get(table, LoadStats())
        rejected_count = (rejected or {}).get(table, stats.rejected)
        print(
            f"| {table} | {row_count} | {stats.inserted} | "
            f"{stats.already_existing} | {rejected_count} |"
        )


def _rejected_by_table(
    datasets: Mapping[str, pd.DataFrame],
    issues: list[ValidationIssue],
) -> dict[str, int]:
    return {
        table: rejected_row_count(
            issues, f"{table}.csv", len(datasets[table]) if table in datasets else 0
        )
        for table in SUPPORTED_TABLES
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Validate all seed CSVs without connecting to or changing Neon.",
    )
    args = parser.parse_args()

    try:
        datasets = read_datasets(SEED_DATA_DIR)
    except DatasetValidationError as exc:
        print("Seed validation failed; no rows were inserted.")
        print_validation_issues(exc.issues)
        _print_load_report({}, rejected=_rejected_by_table({}, exc.issues))
        return 1

    issues = validate_datasets(datasets)
    if issues:
        print("Seed validation failed; no rows were inserted.")
        print_validation_issues(issues)
        _print_load_report(datasets, rejected=_rejected_by_table(datasets, issues))
        return 1

    if args.validate_only:
        print("Seed validation passed; no database connection was opened.")
        _print_load_report(datasets)
        return 0

    try:
        records = prepare_records(datasets)
        with get_connection() as connection:
            results = insert_seed_data(connection, records)
    except (RuntimeError, psycopg.Error) as exc:
        print(f"Seed loading failed; transaction was rolled back: {exc}")
        return 1

    _print_load_report(datasets, results)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
