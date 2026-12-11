"""Apply the supplied Type 2 customer changes after the baseline dbt snapshot."""

from __future__ import annotations

import argparse
from pathlib import Path

import psycopg

from data_project_setup.common.validation import (
    DatasetValidationError,
    prepare_records,
    print_validation_issues,
    read_dataset,
    rejected_row_count,
    validate_datasets,
)
from data_project_setup.config import CHANGE_BATCH_DIR
from data_project_setup.neon import apply_customer_changes, get_connection

DEFAULT_BATCH = CHANGE_BATCH_DIR / "type2_customers" / "customers_scd2_changes.csv"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--file",
        default=str(DEFAULT_BATCH),
        help="Customer changes CSV (defaults to the supplied Type 2 batch).",
    )
    parser.add_argument(
        "--confirm-baseline-snapshot",
        action="store_true",
        help="Confirm that the initial dbt snapshot has already been created.",
    )
    args = parser.parse_args()
    if not args.confirm_baseline_snapshot:
        parser.error(
            "refusing to apply changes before the baseline snapshot; "
            "pass --confirm-baseline-snapshot after creating it"
        )

    try:
        batch_path = Path(args.file)
        frame = read_dataset(batch_path)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Could not read customer changes: {exc}")
        return 1

    filename = batch_path.name
    datasets = {"customers": frame}
    filenames = {"customers": filename}
    issues = validate_datasets(datasets, filenames)
    if issues:
        print("Customer change validation failed; no rows were applied.")
        print_validation_issues(issues)
        rejected = rejected_row_count(issues, filename, len(frame))
        print(
            f"Inserted: 0; updated: 0; unchanged: 0; rejected: {rejected}"
        )
        return 1

    try:
        records = prepare_records(datasets, filenames)["customers"]
        with get_connection() as connection:
            stats = apply_customer_changes(connection, records)
    except (DatasetValidationError, RuntimeError, psycopg.Error) as exc:
        print(f"Customer change application failed; transaction rolled back: {exc}")
        return 1

    print(
        f"Inserted: {stats.inserted}; updated: {stats.updated}; "
        f"unchanged: {stats.unchanged}; rejected: {stats.rejected}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
