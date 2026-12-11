"""Shared command-line support for applying validated CSV change batches."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pandas as pd
import psycopg

from data_project_setup.common.validation import (
    DatasetValidationError,
    prepare_records,
    print_validation_issues,
    read_dataset,
    rejected_row_count,
    validate_datasets,
)
from data_project_setup.neon import LoadStats, get_connection


BatchOperation = Callable[
    [psycopg.Connection, list[dict[str, Any]]],
    LoadStats,
]


def apply_change_batch(
    batch_path: Path,
    table: str,
    description: str,
    operation: BatchOperation,
) -> int:
    try:
        frame = read_dataset(batch_path)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Could not read {description} changes: {exc}")
        return 1

    filename = batch_path.name
    datasets: dict[str, pd.DataFrame] = {table: frame}
    filenames = {table: filename}
    issues = validate_datasets(datasets, filenames)
    if issues:
        print(f"{description} change validation failed; no rows were applied.")
        print_validation_issues(issues)
        rejected = rejected_row_count(issues, filename, len(frame))
        print(
            f"Inserted: 0; updated: 0; unchanged: 0; "
            f"already existing: 0; rejected: {rejected}"
        )
        return 1

    try:
        records = prepare_records(datasets, filenames)[table]
        with get_connection() as connection:
            stats = operation(connection, records)
    except (DatasetValidationError, RuntimeError, psycopg.Error) as exc:
        print(
            f"{description} change application failed; "
            f"transaction rolled back: {exc}"
        )
        return 1

    print(
        f"Inserted: {stats.inserted}; updated: {stats.updated}; "
        f"unchanged: {stats.unchanged}; already existing: {stats.already_existing}; "
        f"rejected: {stats.rejected}"
    )
    return 0
