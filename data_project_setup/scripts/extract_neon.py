"""Extract Neon source tables into date-wise local CSV landing folders."""

from __future__ import annotations

import argparse
import csv
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import psycopg

from data_project_setup.common.schemas import LOAD_ORDER
from data_project_setup.config import EXTRACT_OUTPUT_DIR
from data_project_setup.neon import extract_table, get_connection


def _parse_since(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            "since must be an ISO-8601 timestamp"
        ) from exc
    if parsed.utcoffset() is not None:
        raise argparse.ArgumentTypeError(
            "since must not include a timezone; source columns use TIMESTAMP"
        )
    return parsed


def _csv_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.isoformat(sep=" ")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, bool):
        return str(value).lower()
    return str(value)


def _write_table(path: Path, table: str, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if rows:
        columns = list(rows[0])
    else:
        from data_project_setup.common.schemas import TABLE_SCHEMAS

        columns = [column.name for column in TABLE_SCHEMAS[table].columns]
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(
            {column: _csv_value(row.get(column)) for column in columns}
            for row in rows
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--batch-id",
        help="Optional run label; the source schema has no batch-ID filter.",
    )
    parser.add_argument(
        "--load-date",
        type=date.fromisoformat,
        default=date.today(),
        help="Landing date in YYYY-MM-DD format (default: today).",
    )
    parser.add_argument(
        "--since",
        type=_parse_since,
        help="Optional inclusive updated_at watermark in ISO-8601 format.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=EXTRACT_OUTPUT_DIR,
        help="Landing root directory.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace same-date extraction CSVs if they already exist.",
    )
    args = parser.parse_args()

    output_paths = {
        table: args.output_dir / table / args.load_date.isoformat() / f"{table}.csv"
        for table in LOAD_ORDER
    }
    existing = [path for path in output_paths.values() if path.exists()]
    if existing and not args.overwrite:
        print(
            "Refusing to replace existing extraction files: "
            + ", ".join(str(path) for path in existing)
            + ". Re-run with --overwrite if replacement is intended."
        )
        return 1

    try:
        with get_connection() as connection:
            for table, path in output_paths.items():
                rows = extract_table(connection, table, args.since)
                _write_table(path, table, rows)
                label = f", batch_id={args.batch_id}" if args.batch_id else ""
                print(f"{table}: extracted {len(rows)} rows to {path}{label}")
    except (OSError, RuntimeError, psycopg.Error, ValueError) as exc:
        print(f"Neon extraction failed: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
