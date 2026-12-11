"""CSV schema, type, key, foreign-key, and DDL-check validation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import pandas as pd

from data_project_setup.common.schemas import (
    LOAD_ORDER,
    SUPPORTED_TABLES,
    TABLE_SCHEMAS,
    ColumnSchema,
)

BOOLEAN_TRUE = frozenset({"true", "t", "yes", "y", "on", "1"})
BOOLEAN_FALSE = frozenset({"false", "f", "no", "n", "off", "0"})
ALLOWED_ORDER_STATUSES = frozenset({"DELIVERED", "CANCELLED", "PENDING"})


@dataclass(frozen=True)
class ValidationIssue:
    filename: str
    row_number: int | None
    column: str
    reason: str

    def __str__(self) -> str:
        location = self.filename
        if self.row_number is not None:
            location += f": row {self.row_number}"
        if self.column:
            location += f", column {self.column}"
        return f"{location}: {self.reason}"


class DatasetValidationError(ValueError):
    def __init__(self, issues: list[ValidationIssue]) -> None:
        self.issues = issues
        super().__init__("\n".join(str(issue) for issue in issues))


def read_dataset(path: Path) -> pd.DataFrame:
    """Read a CSV without converting empty nullable fields to NaN."""
    try:
        return pd.read_csv(
            path,
            dtype=str,
            keep_default_na=False,
            na_filter=False,
            skip_blank_lines=False,
            encoding="utf-8-sig",
        )
    except FileNotFoundError:
        raise
    except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError) as exc:
        raise ValueError(f"Could not parse CSV {path.name}: {exc}") from exc


def read_datasets(
    directory: Path,
    table_names: tuple[str, ...] = SUPPORTED_TABLES,
) -> dict[str, pd.DataFrame]:
    datasets: dict[str, pd.DataFrame] = {}
    issues: list[ValidationIssue] = []
    for table in table_names:
        path = directory / f"{table}.csv"
        try:
            datasets[table] = read_dataset(path)
        except FileNotFoundError:
            issues.append(
                ValidationIssue(path.name, 1, "file", "required CSV file is missing")
            )
        except ValueError as exc:
            issues.append(ValidationIssue(path.name, 1, "file", str(exc)))
    if issues:
        raise DatasetValidationError(issues)
    return datasets


def _is_blank(value: Any) -> bool:
    return value is None or pd.isna(value) or str(value).strip() == ""


def _parse_value(column: ColumnSchema, value: Any) -> Any:
    if _is_blank(value):
        if column.nullable:
            return None
        raise ValueError("value is required and cannot be blank")

    text = str(value).strip()
    if column.kind == "varchar":
        if column.max_length is not None and len(str(value)) > column.max_length:
            raise ValueError(f"exceeds VARCHAR({column.max_length})")
        return str(value)
    if column.kind == "integer":
        try:
            parsed_integer = int(text)
        except ValueError as exc:
            raise ValueError("must be an integer") from exc
        if not -(2**31) <= parsed_integer < 2**31:
            raise ValueError("is outside the PostgreSQL INTEGER range")
        return parsed_integer
    if column.kind == "numeric":
        try:
            parsed = Decimal(text)
        except InvalidOperation as exc:
            raise ValueError("must be a number") from exc
        if not parsed.is_finite():
            raise ValueError("must be a finite number")
        if column.scale is not None:
            exponent = parsed.as_tuple().exponent
            if not isinstance(exponent, int):
                raise ValueError("must be a finite number")
            fractional_digits = max(0, -exponent)
            if fractional_digits > column.scale:
                raise ValueError(f"has more than {column.scale} decimal places")
        if column.precision is not None and column.scale is not None:
            exponent = parsed.as_tuple().exponent
            if not isinstance(exponent, int):
                raise ValueError("must be a finite number")
            integer_digits = max(
                0, len(parsed.as_tuple().digits) - max(0, -exponent)
            )
            if integer_digits > column.precision - column.scale:
                raise ValueError(
                    f"exceeds NUMERIC({column.precision},{column.scale})"
                )
        return parsed
    if column.kind == "boolean":
        normalized = text.lower()
        if normalized in BOOLEAN_TRUE:
            return True
        if normalized in BOOLEAN_FALSE:
            return False
        raise ValueError("must be a PostgreSQL boolean value")
    if column.kind == "date":
        try:
            return date.fromisoformat(text)
        except ValueError as exc:
            raise ValueError("must be an ISO-8601 date") from exc
    if column.kind == "timestamp":
        try:
            parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("must be an ISO-8601 timestamp") from exc
        if parsed.utcoffset() is not None:
            raise ValueError("must not include a timezone (DDL uses TIMESTAMP)")
        return parsed
    raise ValueError(f"unsupported schema type {column.kind!r}")


def validate_datasets(
    datasets: dict[str, pd.DataFrame],
    filenames: dict[str, str] | None = None,
) -> list[ValidationIssue]:
    """Validate loaded frames using the supplied DDL as the source of truth."""
    names = filenames or {table: f"{table}.csv" for table in datasets}
    issues: list[ValidationIssue] = []
    parsed_rows: dict[str, list[dict[str, Any]]] = {}

    for table in datasets:
        if table not in TABLE_SCHEMAS:
            issues.append(
                ValidationIssue(names.get(table, table), 1, "table", "unsupported table")
            )

    for table in LOAD_ORDER:
        if table not in datasets:
            continue

        schema = TABLE_SCHEMAS[table]
        frame = datasets[table]
        filename = names.get(table, f"{table}.csv")
        expected_columns = [column.name for column in schema.columns]
        actual_columns = list(frame.columns)
        for column in expected_columns:
            if column not in actual_columns:
                issues.append(
                    ValidationIssue(filename, 1, column, "required column is missing")
                )
        for column in actual_columns:
            if column not in expected_columns:
                issues.append(
                    ValidationIssue(filename, 1, str(column), "unexpected column")
                )

        table_parsed: list[dict[str, Any]] = []
        for row_number, (_, row) in enumerate(frame.iterrows(), start=2):
            parsed: dict[str, Any] = {}
            for column in schema.columns:
                if column.name not in frame.columns:
                    continue
                try:
                    parsed[column.name] = _parse_value(column, row[column.name])
                except (ValueError, TypeError) as exc:
                    issues.append(
                        ValidationIssue(filename, row_number, column.name, str(exc))
                    )

            if schema.primary_key in frame.columns:
                key_value = row[schema.primary_key]
                if _is_blank(key_value):
                    issues.append(
                        ValidationIssue(
                            filename,
                            row_number,
                            schema.primary_key,
                            "primary key cannot be null or blank",
                        )
                    )
            table_parsed.append(parsed)

        if schema.primary_key in frame.columns:
            key_values = frame[schema.primary_key]
            duplicate_mask = key_values.duplicated(keep=False) & key_values.map(
                lambda value: not _is_blank(value)
            )
            for row_number, is_duplicate in enumerate(
                duplicate_mask.tolist(), start=2
            ):
                if not is_duplicate:
                    continue
                issues.append(
                    ValidationIssue(
                        filename,
                        row_number,
                        schema.primary_key,
                        f"duplicate primary key "
                        f"{frame.iloc[row_number - 2][schema.primary_key]!r}",
                    )
                )

        parsed_rows[table] = table_parsed

    for table, schema in TABLE_SCHEMAS.items():
        if table not in datasets:
            continue
        frame = datasets[table]
        filename = names.get(table, f"{table}.csv")
        rows = parsed_rows.get(table, [])

        for foreign_key in schema.foreign_keys:
            if foreign_key.column not in frame.columns:
                continue
            parent = datasets.get(foreign_key.referenced_table)
            if parent is None or foreign_key.referenced_column not in parent.columns:
                continue
            parent_keys = {
                str(value)
                for value in parent[foreign_key.referenced_column]
                if not _is_blank(value)
            }
            for row_number, value in enumerate(
                frame[foreign_key.column].tolist(), start=2
            ):
                if not _is_blank(value) and str(value) not in parent_keys:
                    issues.append(
                        ValidationIssue(
                            filename,
                            row_number,
                            foreign_key.column,
                            f"orphan reference {value!r}; no matching "
                            f"{foreign_key.referenced_table}."
                            f"{foreign_key.referenced_column}",
                        )
                    )

        for row_offset, parsed in enumerate(rows):
            row_number = row_offset + 2
            if table == "restaurants":
                rating = parsed.get("restaurant_rating")
                if rating is not None and not Decimal("0") <= rating <= Decimal("5"):
                    issues.append(
                        ValidationIssue(
                            filename, row_number, "restaurant_rating", "must be between 0 and 5"
                        )
                    )
            elif table == "food_items":
                price = parsed.get("unit_price")
                if price is not None and price < 0:
                    issues.append(
                        ValidationIssue(
                            filename, row_number, "unit_price", "must be nonnegative"
                        )
                    )
            elif table == "orders":
                quantity = parsed.get("quantity")
                unit_price = parsed.get("unit_price")
                discount = parsed.get("discount_amount")
                tax = parsed.get("tax_amount")
                delivery_fee = parsed.get("delivery_fee")
                rating = parsed.get("customer_rating")
                checks = (
                    ("quantity", quantity is not None and quantity <= 0, "must be positive"),
                    ("unit_price", unit_price is not None and unit_price < 0, "must be nonnegative"),
                    ("discount_amount", discount is not None and discount < 0, "must be nonnegative"),
                    ("tax_amount", tax is not None and tax < 0, "must be nonnegative"),
                    ("delivery_fee", delivery_fee is not None and delivery_fee < 0, "must be nonnegative"),
                    (
                        "discount_amount",
                        discount is not None
                        and quantity is not None
                        and unit_price is not None
                        and discount > quantity * unit_price,
                        "cannot exceed quantity multiplied by unit_price",
                    ),
                    (
                        "customer_rating",
                        rating is not None
                        and not Decimal("1") <= rating <= Decimal("5"),
                        "must be between 1 and 5 when supplied",
                    ),
                    (
                        "order_status",
                        parsed.get("order_status") is not None
                        and parsed["order_status"] not in ALLOWED_ORDER_STATUSES,
                        "must be DELIVERED, CANCELLED, or PENDING",
                    ),
                )
                for column, invalid, reason in checks:
                    if invalid:
                        issues.append(
                            ValidationIssue(filename, row_number, column, reason)
                        )
    return issues


def prepare_records(
    datasets: dict[str, pd.DataFrame],
    filenames: dict[str, str] | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Convert validated CSV values to Python values Psycopg adapts correctly."""
    issues = validate_datasets(datasets, filenames)
    if issues:
        raise DatasetValidationError(issues)

    records: dict[str, list[dict[str, Any]]] = {}
    for table in LOAD_ORDER:
        if table not in datasets:
            continue
        frame = datasets[table]
        schema = TABLE_SCHEMAS[table]
        records[table] = [
            {
                column.name: _parse_value(column, row[column.name])
                for column in schema.columns
            }
            for _, row in frame.iterrows()
        ]
    return records


def rejected_row_count(
    issues: list[ValidationIssue],
    filename: str,
    total_rows: int | None = None,
) -> int:
    """Count distinct data rows with issues, excluding header/file-level errors."""
    file_issues = [issue for issue in issues if issue.filename == filename]
    if total_rows is not None and any(
        issue.row_number == 1 for issue in file_issues
    ):
        return total_rows
    return len(
        {
            issue.row_number
            for issue in file_issues
            if issue.row_number is not None and issue.row_number >= 2
        }
    )


def print_validation_issues(issues: list[ValidationIssue]) -> None:
    for issue in issues:
        print(f"  - {issue}")
