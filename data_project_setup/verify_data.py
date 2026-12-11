"""Verify Neon source structure and data integrity without modifying the database."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from typing import Any

import psycopg
from psycopg import sql

from data_project_setup.common.schemas import (
    EXPECTED_CHECKS,
    EXPECTED_INDEXES,
    LOAD_ORDER,
    TABLE_SCHEMAS,
)
from data_project_setup.common.validation import read_datasets
from data_project_setup.config import SEED_DATA_DIR, TARGET_DATABASE_NAME
from data_project_setup.neon import get_connection


@dataclass(frozen=True)
class VerificationCheck:
    name: str
    passed: bool
    details: str


@dataclass
class VerificationReport:
    checks: list[VerificationCheck]
    row_counts: dict[str, int]

    @property
    def passed(self) -> bool:
        return all(check.passed for check in self.checks)


def _add(
    checks: list[VerificationCheck], name: str, passed: bool, details: str
) -> None:
    checks.append(VerificationCheck(name, passed, details))


def _required_row(cursor: psycopg.Cursor) -> tuple[Any, ...]:
    row = cursor.fetchone()
    if row is None:
        raise RuntimeError("A verification query returned no result row")
    return row


def verify_database(
    connection: psycopg.Connection,
    source_datasets: dict[str, Any] | None = None,
) -> VerificationReport:
    checks: list[VerificationCheck] = []
    row_counts: dict[str, int] = {}

    database_name = _required_row(
        connection.execute("SELECT current_database() AS name")
    )[0]
    _add(
        checks,
        "Database name",
        database_name == TARGET_DATABASE_NAME,
        f"connected to {database_name!r}; expected {TARGET_DATABASE_NAME!r}",
    )

    schema_exists = _required_row(
        connection.execute(
            "SELECT EXISTS (SELECT 1 FROM information_schema.schemata "
            "WHERE schema_name = 'raw') AS exists"
        )
    )[0]
    _add(checks, "raw schema", schema_exists, "schema exists" if schema_exists else "schema is missing")

    table_rows = connection.execute(
        """
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'raw' AND table_type = 'BASE TABLE'
        """
    ).fetchall()
    actual_tables = {row[0] for row in table_rows}
    expected_tables = set(TABLE_SCHEMAS)
    _add(
        checks,
        "Source tables",
        actual_tables == expected_tables,
        f"found {sorted(actual_tables)}; expected {sorted(expected_tables)}",
    )

    column_rows = connection.execute(
        """
        SELECT table_name, column_name, udt_name,
               character_maximum_length, numeric_precision, numeric_scale,
               is_nullable
        FROM information_schema.columns
        WHERE table_schema = 'raw'
        """
    ).fetchall()
    actual_columns: dict[str, dict[str, dict[str, Any]]] = {}
    for row in column_rows:
        (
            table_name,
            column_name,
            udt_name,
            character_length,
            numeric_precision,
            numeric_scale,
            is_nullable,
        ) = row
        actual_columns.setdefault(table_name, {})[column_name] = {
            "udt_name": udt_name,
            "character_maximum_length": character_length,
            "numeric_precision": numeric_precision,
            "numeric_scale": numeric_scale,
            "is_nullable": is_nullable,
        }
    kind_to_udt = {
        "varchar": "varchar",
        "numeric": "numeric",
        "integer": "int4",
        "boolean": "bool",
        "date": "date",
        "timestamp": "timestamp",
    }
    for table, schema in TABLE_SCHEMAS.items():
        if table not in actual_tables:
            continue
        observed = actual_columns.get(table, {})
        expected_names = {column.name for column in schema.columns}
        column_ok = set(observed) == expected_names
        for column in schema.columns:
            actual = observed.get(column.name)
            if actual is None:
                column_ok = False
                continue
            column_ok &= actual["udt_name"] == kind_to_udt[column.kind]
            column_ok &= (actual["is_nullable"] == "YES") == column.nullable
            if column.max_length is not None:
                column_ok &= actual["character_maximum_length"] == column.max_length
            if column.precision is not None:
                column_ok &= actual["numeric_precision"] == column.precision
            if column.scale is not None:
                column_ok &= actual["numeric_scale"] == column.scale
        _add(
            checks,
            f"Columns: raw.{table}",
            bool(column_ok),
            "column names, types, lengths, and nullability match DDL"
            if column_ok
            else "column definition differs from supplied DDL",
        )

    primary_rows = connection.execute(
        """
        SELECT tc.table_name, kcu.column_name
        FROM information_schema.table_constraints tc
        JOIN information_schema.key_column_usage kcu
          ON tc.constraint_schema = kcu.constraint_schema
         AND tc.constraint_name = kcu.constraint_name
         AND tc.table_name = kcu.table_name
        WHERE tc.constraint_schema = 'raw'
          AND tc.constraint_type = 'PRIMARY KEY'
        """
    ).fetchall()
    actual_primary = {(row[0], row[1]) for row in primary_rows}
    expected_primary = {
        (table, schema.primary_key) for table, schema in TABLE_SCHEMAS.items()
    }
    _add(
        checks,
        "Primary keys",
        actual_primary == expected_primary,
        f"found {sorted(actual_primary)}; expected {sorted(expected_primary)}",
    )

    foreign_rows = connection.execute(
        """
        SELECT tc.table_name, kcu.column_name,
               ccu.table_name AS referenced_table,
               ccu.column_name AS referenced_column
        FROM information_schema.table_constraints tc
        JOIN information_schema.key_column_usage kcu
          ON tc.constraint_schema = kcu.constraint_schema
         AND tc.constraint_name = kcu.constraint_name
         AND tc.table_name = kcu.table_name
        JOIN information_schema.constraint_column_usage ccu
          ON tc.constraint_schema = ccu.constraint_schema
         AND tc.constraint_name = ccu.constraint_name
        WHERE tc.constraint_schema = 'raw'
          AND tc.constraint_type = 'FOREIGN KEY'
        """
    ).fetchall()
    actual_foreign = {
        (
            row[0],
            row[1],
            row[2],
            row[3],
        )
        for row in foreign_rows
    }
    expected_foreign = {
        (table, fk.column, fk.referenced_table, fk.referenced_column)
        for table, schema in TABLE_SCHEMAS.items()
        for fk in schema.foreign_keys
    }
    _add(
        checks,
        "Foreign keys",
        actual_foreign == expected_foreign,
        f"found {sorted(actual_foreign)}; expected {sorted(expected_foreign)}",
    )

    check_rows = connection.execute(
        """
        SELECT t.relname AS table_name, c.conname AS constraint_name
        FROM pg_constraint c
        JOIN pg_class t ON t.oid = c.conrelid
        JOIN pg_namespace n ON n.oid = t.relnamespace
        WHERE n.nspname = 'raw' AND c.contype = 'c'
        """
    ).fetchall()
    actual_checks: dict[str, set[str]] = {}
    for row in check_rows:
        actual_checks.setdefault(row[0], set()).add(row[1])
    for table, expected in EXPECTED_CHECKS.items():
        if table in actual_tables:
            _add(
                checks,
                f"CHECK constraints: raw.{table}",
                expected <= actual_checks.get(table, set()),
                f"expected {sorted(expected)}",
            )

    index_rows = connection.execute(
        "SELECT tablename, indexname FROM pg_indexes WHERE schemaname = 'raw'"
    ).fetchall()
    actual_indexes: dict[str, set[str]] = {}
    for row in index_rows:
        actual_indexes.setdefault(row[0], set()).add(row[1])
    for table, expected in EXPECTED_INDEXES.items():
        _add(
            checks,
            f"Indexes: raw.{table}",
            expected <= actual_indexes.get(table, set()),
            f"expected {sorted(expected)}",
        )

    existing_tables = actual_tables.intersection(TABLE_SCHEMAS)
    for table in LOAD_ORDER:
        if table not in existing_tables:
            continue
        schema = TABLE_SCHEMAS[table]
        qualified = sql.SQL("{}.{}").format(
            sql.Identifier("raw"), sql.Identifier(table)
        )
        count = _required_row(
            connection.execute(
                sql.SQL("SELECT COUNT(*) AS count FROM {}").format(qualified)
            )
        )[0]
        row_counts[table] = count
        key = sql.Identifier(schema.primary_key)
        invalid_keys = _required_row(
            connection.execute(
                sql.SQL(
                    "SELECT COUNT(*) AS count FROM {} "
                    "WHERE {} IS NULL OR BTRIM({}::text) = ''"
                ).format(qualified, key, key)
            )
        )[0]
        _add(
            checks,
            f"Primary-key values: raw.{table}",
            invalid_keys == 0,
            f"{invalid_keys} null or blank values",
        )
        duplicate_count = _required_row(
            connection.execute(
                sql.SQL(
                    "SELECT COUNT(*) AS count FROM ("
                    "SELECT {} FROM {} GROUP BY {} HAVING COUNT(*) > 1"
                    ") duplicates"
                ).format(key, qualified, key)
            )
        )[0]
        _add(
            checks,
            f"Duplicate primary keys: raw.{table}",
            duplicate_count == 0,
            f"{duplicate_count} duplicate key groups",
        )

    for table, schema in TABLE_SCHEMAS.items():
        if table not in existing_tables:
            continue
        for foreign_key in schema.foreign_keys:
            if foreign_key.referenced_table not in existing_tables:
                _add(
                    checks,
                    f"Orphans: raw.{table}.{foreign_key.column}",
                    False,
                    f"referenced table raw.{foreign_key.referenced_table} is missing",
                )
                continue
            orphan_count = _required_row(
                connection.execute(
                    sql.SQL(
                        "SELECT COUNT(*) AS count FROM {} child "
                        "LEFT JOIN {} parent ON child.{} = parent.{} "
                        "WHERE child.{} IS NOT NULL AND parent.{} IS NULL"
                    ).format(
                        sql.Identifier("raw", table),
                        sql.Identifier("raw", foreign_key.referenced_table),
                        sql.Identifier(foreign_key.column),
                        sql.Identifier(foreign_key.referenced_column),
                        sql.Identifier(foreign_key.column),
                        sql.Identifier(foreign_key.referenced_column),
                    )
                )
            )[0]
            _add(
                checks,
                f"Orphans: raw.{table}.{foreign_key.column}",
                orphan_count == 0,
                f"{orphan_count} orphan rows",
            )

    business_queries = {
        "restaurants": (
            "restaurant_rating IS NOT NULL AND NOT (restaurant_rating BETWEEN 0 AND 5)",
        ),
        "food_items": ("unit_price IS NOT NULL AND unit_price < 0",),
        "orders": (
            "quantity <= 0",
            "unit_price < 0",
            "discount_amount < 0",
            "tax_amount < 0",
            "delivery_fee < 0",
            "discount_amount > quantity * unit_price",
            "customer_rating IS NOT NULL AND NOT (customer_rating BETWEEN 1 AND 5)",
            "order_status NOT IN ('DELIVERED', 'CANCELLED', 'PENDING')",
        ),
    }
    for table, predicates in business_queries.items():
        if table not in existing_tables:
            continue
        predicate = sql.SQL(" OR ").join(sql.SQL(part) for part in predicates)
        invalid_count = _required_row(
            connection.execute(
                sql.SQL("SELECT COUNT(*) AS count FROM {} WHERE {}").format(
                    sql.Identifier("raw", table), predicate
                )
            )
        )[0]
        _add(
            checks,
            f"Business rules: raw.{table}",
            invalid_count == 0,
            f"{invalid_count} violating rows",
        )

    if source_datasets is not None:
        for table, frame in source_datasets.items():
            if table not in existing_tables:
                _add(
                    checks,
                    f"Source reconciliation: raw.{table}",
                    False,
                    "database table is missing",
                )
                continue
            schema = TABLE_SCHEMAS[table]
            source_keys = set(frame[schema.primary_key].astype(str))
            database_keys = {
                str(row[0])
                for row in connection.execute(
                    sql.SQL("SELECT {} FROM {}").format(
                        sql.Identifier(schema.primary_key),
                        sql.Identifier("raw", table),
                    )
                ).fetchall()
            }
            matched = source_keys == database_keys
            _add(
                checks,
                f"Source reconciliation: raw.{table}",
                matched,
                f"CSV rows={len(frame)}, database rows={row_counts.get(table, 0)}, "
                f"missing keys={len(source_keys - database_keys)}, "
                f"unexpected keys={len(database_keys - source_keys)}",
            )
    return VerificationReport(checks, row_counts)


def print_report(report: VerificationReport) -> None:
    print("Neon verification report")
    for check in report.checks:
        result = "PASS" if check.passed else "FAIL"
        print(f"[{result}] {check.name}: {check.details}")
    if report.row_counts:
        print("Row counts:")
        for table, count in report.row_counts.items():
            print(f"  {table}: {count}")
    print(f"Overall: {'PASS' if report.passed else 'FAIL'}")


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
        print(f"Verification could not complete: {exc}")
        return 1
    print_report(report)
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
