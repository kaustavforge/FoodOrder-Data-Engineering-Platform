"""Shared Psycopg operations for the FoodOrder Neon source database."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

import psycopg
from psycopg import sql

from data_project_setup.common.schemas import LOAD_ORDER, TABLE_SCHEMAS
from data_project_setup.config import TARGET_DATABASE_NAME, get_database_url


@dataclass
class LoadStats:
    inserted: int = 0
    already_existing: int = 0
    updated: int = 0
    unchanged: int = 0
    rejected: int = 0


def assert_target_database(connection: psycopg.Connection) -> None:
    row = connection.execute("SELECT current_database() AS name").fetchone()
    actual_name = row[0] if row is not None else None
    if actual_name != TARGET_DATABASE_NAME:
        raise RuntimeError(
            f"Connected database is {actual_name!r}; expected "
            f"{TARGET_DATABASE_NAME!r}. No operation was performed."
        )


def get_connection() -> psycopg.Connection:
    """Open a Psycopg 3 connection; connection context managers own transactions."""
    connection = psycopg.connect(get_database_url())
    try:
        assert_target_database(connection)
    except (RuntimeError, psycopg.Error):
        connection.close()
        raise
    return connection


def insert_seed_data(
    connection: psycopg.Connection,
    records: dict[str, list[dict[str, Any]]],
) -> dict[str, LoadStats]:
    """Insert seed rows without modifying records already present."""
    assert_target_database(connection)
    unsupported_tables = set(records) - set(TABLE_SCHEMAS)
    if unsupported_tables:
        raise ValueError(
            f"Unsupported seed tables: {', '.join(sorted(unsupported_tables))}"
        )
    results: dict[str, LoadStats] = {}
    for table in LOAD_ORDER:
        if table not in records:
            continue
        schema = TABLE_SCHEMAS[table]
        columns = [column.name for column in schema.columns]
        query = sql.SQL(
            "INSERT INTO {}.{} ({}) VALUES ({}) "
            "ON CONFLICT ({}) DO NOTHING"
        ).format(
            sql.Identifier("raw"),
            sql.Identifier(table),
            sql.SQL(", ").join(sql.Identifier(column) for column in columns),
            sql.SQL(", ").join(sql.Placeholder() for _ in columns),
            sql.Identifier(schema.primary_key),
        )
        stats = LoadStats()
        for record in records[table]:
            cursor = connection.execute(query, [record[column] for column in columns])
            if cursor.rowcount == 1:
                stats.inserted += 1
            else:
                stats.already_existing += 1
        results[table] = stats
    return results


def apply_customer_changes(
    connection: psycopg.Connection,
    records: list[dict[str, Any]],
) -> LoadStats:
    """Apply newer current-state customer rows while preserving snapshot history."""
    return _apply_newer_records(connection, "customers", records)


def apply_type1_changes(
    connection: psycopg.Connection,
    table: str,
    records: list[dict[str, Any]],
) -> LoadStats:
    """Overwrite newer restaurant or food-item current-state rows."""
    if table not in {"restaurants", "food_items"}:
        raise ValueError(f"Unsupported Type 1 change table: {table}")
    return _apply_newer_records(connection, table, records)


def _apply_newer_records(
    connection: psycopg.Connection,
    table: str,
    records: list[dict[str, Any]],
) -> LoadStats:
    assert_target_database(connection)
    schema = TABLE_SCHEMAS[table]
    columns = [column.name for column in schema.columns]
    key = schema.primary_key
    insert_query = sql.SQL(
        "INSERT INTO {}.{} ({}) VALUES ({}) "
        "ON CONFLICT ({}) DO NOTHING"
    ).format(
        sql.Identifier("raw"),
        sql.Identifier(table),
        sql.SQL(", ").join(sql.Identifier(column) for column in columns),
        sql.SQL(", ").join(sql.Placeholder() for _ in columns),
        sql.Identifier(key),
    )
    update_columns = [column for column in columns if column != key]
    update_query = sql.SQL("UPDATE {}.{} SET {} WHERE {} = %s AND updated_at < %s").format(
        sql.Identifier("raw"),
        sql.Identifier(table),
        sql.SQL(", ").join(
            sql.SQL("{} = %s").format(sql.Identifier(column))
            for column in update_columns
        ),
        sql.Identifier(key),
    )

    stats = LoadStats()
    for record in records:
        cursor = connection.execute(insert_query, [record[column] for column in columns])
        if cursor.rowcount == 1:
            stats.inserted += 1
            continue
        cursor = connection.execute(
            update_query,
            [
                *(record[column] for column in update_columns),
                record[key],
                record["updated_at"],
            ],
        )
        if cursor.rowcount == 1:
            stats.updated += 1
        else:
            stats.unchanged += 1
    return stats


def insert_change_records(
    connection: psycopg.Connection,
    table: str,
    records: list[dict[str, Any]],
) -> LoadStats:
    """Insert new change-batch rows, accepting only identical existing rows."""
    assert_target_database(connection)
    if table not in TABLE_SCHEMAS:
        raise ValueError(f"Unsupported change-batch table: {table}")
    schema = TABLE_SCHEMAS[table]
    columns = [column.name for column in schema.columns]
    key = schema.primary_key
    insert_query = sql.SQL(
        "INSERT INTO {}.{} ({}) VALUES ({}) "
        "ON CONFLICT ({}) DO NOTHING"
    ).format(
        sql.Identifier("raw"),
        sql.Identifier(table),
        sql.SQL(", ").join(sql.Identifier(column) for column in columns),
        sql.SQL(", ").join(sql.Placeholder() for _ in columns),
        sql.Identifier(key),
    )
    select_query = sql.SQL("SELECT {} FROM {}.{} WHERE {} = %s").format(
        sql.SQL(", ").join(sql.Identifier(column) for column in columns),
        sql.Identifier("raw"),
        sql.Identifier(table),
        sql.Identifier(key),
    )

    stats = LoadStats()
    for record in records:
        cursor = connection.execute(insert_query, [record[column] for column in columns])
        if cursor.rowcount == 1:
            stats.inserted += 1
            continue
        existing_row = connection.execute(select_query, (record[key],)).fetchone()
        if existing_row is None:
            raise RuntimeError(
                f"Could not verify existing {table} row {record[key]!r} after conflict."
            )
        existing_record = dict(zip(columns, existing_row, strict=True))
        if existing_record != record:
            raise RuntimeError(
                f"Existing {table} row {record[key]!r} differs from the change batch; "
                "no conflicting row was overwritten."
            )
        stats.already_existing += 1
    return stats


def apply_order_status_updates(
    connection: psycopg.Connection,
    records: list[dict[str, Any]],
) -> LoadStats:
    """Apply newer order rows; fail rather than silently skip missing order IDs."""
    assert_target_database(connection)
    schema = TABLE_SCHEMAS["orders"]
    columns = [column.name for column in schema.columns]
    key = schema.primary_key
    update_columns = [column for column in columns if column != key]
    update_query = sql.SQL(
        "UPDATE {}.{} SET {} WHERE {} = %s AND updated_at < %s"
    ).format(
        sql.Identifier("raw"),
        sql.Identifier("orders"),
        sql.SQL(", ").join(
            sql.SQL("{} = %s").format(sql.Identifier(column))
            for column in update_columns
        ),
        sql.Identifier(key),
    )
    find_query = sql.SQL("SELECT updated_at FROM {}.{} WHERE {} = %s").format(
        sql.Identifier("raw"),
        sql.Identifier("orders"),
        sql.Identifier(key),
    )

    stats = LoadStats()
    for record in records:
        cursor = connection.execute(
            update_query,
            [
                *(record[column] for column in update_columns),
                record[key],
                record["updated_at"],
            ],
        )
        if cursor.rowcount == 1:
            stats.updated += 1
            continue
        existing_row = connection.execute(find_query, (record[key],)).fetchone()
        if existing_row is None:
            raise RuntimeError(
                f"Order {record[key]!r} does not exist; no order status update was applied."
            )
        stats.unchanged += 1
    return stats


def extract_table(
    connection: psycopg.Connection,
    table: str,
    since: datetime | None = None,
) -> list[dict[str, Any]]:
    """Extract one supported raw table, optionally filtering its updated_at value."""
    assert_target_database(connection)
    if table not in TABLE_SCHEMAS:
        raise ValueError(f"Unsupported source table: {table}")
    schema = TABLE_SCHEMAS[table]
    columns = [column.name for column in schema.columns]
    query = sql.SQL("SELECT {} FROM {}.{}").format(
        sql.SQL(", ").join(sql.Identifier(column) for column in columns),
        sql.Identifier("raw"),
        sql.Identifier(table),
    )
    parameters: tuple[Any, ...] = ()
    if since is not None:
        query += sql.SQL(" WHERE {} >= %s").format(sql.Identifier("updated_at"))
        parameters = (since,)
    query += sql.SQL(" ORDER BY {}").format(sql.Identifier(schema.primary_key))
    return [
        dict(zip(columns, row, strict=True))
        for row in connection.execute(query, parameters).fetchall()
    ]
