"""Apply the numbered DDL files locally as a Neon MCP fallback."""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import LiteralString, cast

import psycopg
from psycopg import sql

from data_project_setup.common.schemas import TABLE_SCHEMAS
from data_project_setup.config import DDL_DIR
from data_project_setup.neon import assert_target_database, get_connection

NUMBERED_SQL = re.compile(r"^(\d+)_.*\.sql$", re.IGNORECASE)
EXPECTED_DDL = (
    "01_create_raw_schema.sql",
    "02_create_source_tables.sql",
    "03_create_constraints.sql",
    "04_create_indexes.sql",
)


def discover_ddl_files(directory: Path = DDL_DIR) -> list[Path]:
    """Find numbered SQL files and return them in numeric order."""
    def sort_key(path: Path) -> tuple[int, str]:
        match = NUMBERED_SQL.fullmatch(path.name)
        if match is None:
            raise ValueError(f"Not a numbered DDL file: {path.name}")
        return int(match.group(1)), path.name

    files = [path for path in directory.glob("*.sql") if NUMBERED_SQL.fullmatch(path.name)]
    files.sort(key=sort_key)
    missing = [name for name in EXPECTED_DDL if not (directory / name).is_file()]
    if missing:
        raise FileNotFoundError(f"Required DDL files are missing: {', '.join(missing)}")
    return files


def _preflight_existing_objects(
    connection: psycopg.Connection,
) -> None:
    table_names = list(TABLE_SCHEMAS)
    outside_raw = connection.execute(
        """
        SELECT table_schema, table_name
        FROM information_schema.tables
        WHERE table_schema NOT IN ('raw', 'information_schema')
          AND table_schema NOT LIKE 'pg_%'
          AND table_name = ANY(%s)
        ORDER BY table_schema, table_name
        """,
        (table_names,),
    ).fetchall()
    if outside_raw:
        found = ", ".join(
            f"{row[0]}.{row[1]}" for row in outside_raw
        )
        raise RuntimeError(
            "Similar source objects exist outside raw; no DDL was run: " + found
        )

    existing_columns = connection.execute(
        """
        SELECT table_name, column_name, data_type, udt_name,
               character_maximum_length, numeric_precision, numeric_scale,
               is_nullable
        FROM information_schema.columns
        WHERE table_schema = 'raw' AND table_name = ANY(%s)
        ORDER BY table_name, ordinal_position
        """,
        (table_names,),
    ).fetchall()
    observed: dict[str, list[tuple[object, ...]]] = {}
    for row in existing_columns:
        observed.setdefault(str(row[0]), []).append(row)

    kind_to_udt = {
        "varchar": "varchar",
        "numeric": "numeric",
        "integer": "int4",
        "boolean": "bool",
        "date": "date",
        "timestamp": "timestamp",
    }
    mismatches: list[str] = []
    for table, rows in observed.items():
        expected = TABLE_SCHEMAS[table].columns
        actual_by_name = {row[1]: row for row in rows}
        if set(actual_by_name) != {column.name for column in expected}:
            mismatches.append(f"raw.{table}: columns differ from supplied DDL")
            continue
        for column in expected:
            actual = actual_by_name[column.name]
            if (
                actual[3] != kind_to_udt[column.kind]
                or bool(actual[7] == "YES") != column.nullable
                or (
                    column.max_length is not None
                    and actual[4] != column.max_length
                )
                or (
                    column.precision is not None
                    and actual[5] != column.precision
                )
                or (
                    column.scale is not None
                    and actual[6] != column.scale
                )
            ):
                mismatches.append(
                    f"raw.{table}.{column.name}: existing definition differs from supplied DDL"
                )
    if mismatches:
        raise RuntimeError(
            "Existing raw table definitions do not match; no DDL was run: "
            + "; ".join(mismatches)
        )


def apply_ddl(
    connection: psycopg.Connection, directory: Path = DDL_DIR
) -> list[str]:
    """Preflight and apply numbered DDL files in one transaction."""
    files = discover_ddl_files(directory)
    executed: list[str] = []
    with connection.transaction():
        assert_target_database(connection)
        _preflight_existing_objects(connection)
        for path in files:
            statement = cast(
                LiteralString, path.read_text(encoding="utf-8")
            )
            connection.execute(sql.SQL(statement))
            executed.append(path.name)
    return executed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        with get_connection() as connection:
            executed = apply_ddl(connection)
    except (FileNotFoundError, RuntimeError, psycopg.Error) as exc:
        print(f"DDL setup failed: {exc}")
        return 1
    print("DDL applied successfully:")
    for name in executed:
        print(f"  - {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
