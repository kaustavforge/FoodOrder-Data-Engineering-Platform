"""Generate synthetic incremental CSVs without replacing supplied batches."""

from __future__ import annotations

import argparse
import csv
import random
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

import pandas as pd

from data_project_setup.common.schemas import TABLE_SCHEMAS
from data_project_setup.common.validation import (
    DatasetValidationError,
    read_datasets,
    validate_datasets,
)
from data_project_setup.config import CHANGE_BATCH_DIR, SEED_DATA_DIR

OUTPUTS = {
    "customers": Path("type2_customers/customers_scd2_changes.csv"),
    "restaurants": Path("type1_restaurants/restaurants_type1_changes.csv"),
    "food_items": Path("type1_food_items/food_items_type1_changes.csv"),
    "new_orders": Path("orders/orders_after_customer_changes.csv"),
    "status_updates": Path("orders/order_status_updates.csv"),
}
SEGMENTS = ("NEW", "REGULAR", "PREMIUM")
CITIES = (
    ("Kolkata", "West Bengal"),
    ("Delhi", "Delhi"),
    ("Mumbai", "Maharashtra"),
    ("Bengaluru", "Karnataka"),
    ("Chennai", "Tamil Nadu"),
)
CUISINES = ("INDIAN", "CHINESE", "ITALIAN", "MEXICAN", "THAI", "CONTINENTAL")
CATEGORIES = ("STARTER", "MAIN", "DESSERT", "BEVERAGE")
CENT = Decimal("0.01")


def _format(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.isoformat(sep=" ")
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, bool):
        return str(value).lower()
    return str(value)


def _timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _records(frame: pd.DataFrame) -> list[dict[str, str]]:
    return [
        {str(key): str(value) for key, value in row.items()}
        for row in frame.to_dict(orient="records")
    ]


def _select_existing(
    rows: list[dict[str, str]], count: int, rng: random.Random, label: str
) -> list[dict[str, str]]:
    if count > len(rows):
        raise ValueError(f"Requested {count} {label} changes, but only {len(rows)} exist")
    return rng.sample(rows, count)


def _write_csv(path: Path, table: str, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    columns = [column.name for column in TABLE_SCHEMAS[table].columns]
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(
            {column: _format(row.get(column)) for column in columns}
            for row in rows
        )


def _frame(table: str, rows: list[dict[str, Any]]) -> pd.DataFrame:
    return pd.DataFrame(
        rows,
        columns=[column.name for column in TABLE_SCHEMAS[table].columns],
    )


def generate_batches(
    seed_data: dict[str, pd.DataFrame],
    customer_count: int,
    restaurant_count: int,
    food_item_count: int,
    new_order_count: int,
    status_update_count: int,
    seed: int,
) -> dict[str, list[dict[str, Any]]]:
    if min(
        customer_count,
        restaurant_count,
        food_item_count,
        new_order_count,
        status_update_count,
    ) < 0:
        raise ValueError("Batch sizes cannot be negative")

    rng = random.Random(seed)
    customers = _records(seed_data["customers"])
    restaurants = _records(seed_data["restaurants"])
    food_items = _records(seed_data["food_items"])
    orders = _records(seed_data["orders"])
    batch_start = datetime.now().replace(microsecond=0)

    customer_changes: list[dict[str, Any]] = []
    for index, row in enumerate(
        _select_existing(customers, customer_count, rng, "customers")
    ):
        changed = dict(row)
        changed["city"], changed["state"] = rng.choice(
            [pair for pair in CITIES if pair != (row["city"], row["state"])]
        )
        changed["customer_segment"] = rng.choice(
            [segment for segment in SEGMENTS if segment != row["customer_segment"]]
        )
        changed["updated_at"] = (
            max(_timestamp(row["updated_at"]), batch_start) + timedelta(days=index + 1)
        ).isoformat(sep=" ")
        customer_changes.append(changed)

    restaurant_changes: list[dict[str, Any]] = []
    for index, row in enumerate(
        _select_existing(restaurants, restaurant_count, rng, "restaurants")
    ):
        changed = dict(row)
        changed["restaurant_name"] = f"{row['restaurant_name']} Updated"[:200]
        if changed["restaurant_name"] == row["restaurant_name"]:
            changed["restaurant_name"] = f"{row['restaurant_name'][:192]} Revised"
        changed["cuisine_type"] = rng.choice(
            [cuisine for cuisine in CUISINES if cuisine != row["cuisine_type"]]
        )
        changed["updated_at"] = (
            max(_timestamp(row["updated_at"]), batch_start) + timedelta(days=index + 1)
        ).isoformat(sep=" ")
        restaurant_changes.append(changed)

    food_changes: list[dict[str, Any]] = []
    for index, row in enumerate(
        _select_existing(food_items, food_item_count, rng, "food items")
    ):
        changed = dict(row)
        changed["item_name"] = f"{row['item_name']} Updated"[:200]
        if changed["item_name"] == row["item_name"]:
            changed["item_name"] = f"{row['item_name'][:192]} Revised"
        changed["category"] = rng.choice(
            [category for category in CATEGORIES if category != row["category"]]
        )
        updated_price = Decimal(row["unit_price"]) + Decimal("5.00")
        if updated_price > Decimal("9999999999.99"):
            updated_price = Decimal(row["unit_price"]) - Decimal("5.00")
        if updated_price < 0:
            updated_price = Decimal(row["unit_price"])
        changed["unit_price"] = format(
            updated_price.quantize(CENT), "f"
        )
        changed["updated_at"] = (
            max(_timestamp(row["updated_at"]), batch_start) + timedelta(days=index + 1)
        ).isoformat(sep=" ")
        food_changes.append(changed)

    changed_customer_ids = [row["customer_id"] for row in customer_changes]
    if new_order_count and not changed_customer_ids:
        raise ValueError("New orders require at least one customer change")
    if new_order_count and (not restaurants or not food_items):
        raise ValueError("New orders require restaurants and food items")

    existing_order_ids = {row["order_id"] for row in orders}
    latest_customer_update = max(
        (_timestamp(row["updated_at"]) for row in customer_changes),
        default=batch_start,
    )
    new_orders: list[dict[str, Any]] = []
    for index in range(1, new_order_count + 1):
        order_id = f"OTEST{index:05d}"
        if order_id in existing_order_ids:
            raise ValueError(
                f"Generated order id {order_id} already exists in the seed dataset"
            )
        customer_id = changed_customer_ids[(index - 1) % len(changed_customer_ids)]
        food = rng.choice(food_items)
        matching_restaurants = [
            row for row in restaurants if row["restaurant_id"] == food["restaurant_id"]
        ]
        if not matching_restaurants:
            raise ValueError(
                f"Food item {food['food_item_id']} references a missing restaurant"
            )
        order_time = (latest_customer_update + timedelta(days=index)).replace(
            hour=9, minute=0
        )
        quantity = (index % 3) + 1
        unit_price = Decimal(food["unit_price"]).quantize(CENT)
        discount = (unit_price * quantity * Decimal("0.05")).quantize(CENT)
        tax = ((unit_price * quantity - discount) * Decimal("0.05")).quantize(CENT)
        delivery_time = order_time + timedelta(minutes=40)
        new_orders.append(
            {
                "order_id": order_id,
                "customer_id": customer_id,
                "restaurant_id": food["restaurant_id"],
                "food_item_id": food["food_item_id"],
                "order_timestamp": order_time.isoformat(sep=" "),
                "quantity": quantity,
                "unit_price": format(unit_price, "f"),
                "discount_amount": format(discount, "f"),
                "tax_amount": format(tax, "f"),
                "delivery_fee": "30.00",
                "payment_method": "UPI",
                "order_status": "DELIVERED",
                "delivery_timestamp": delivery_time.isoformat(sep=" "),
                "customer_rating": "5.0",
                "updated_at": delivery_time.isoformat(sep=" "),
            }
        )

    pending_orders = [
        row for row in orders if row["order_status"] == "PENDING"
    ]
    selected_pending = _select_existing(
        pending_orders, status_update_count, rng, "pending orders"
    )
    status_updates: list[dict[str, Any]] = []
    for index, row in enumerate(selected_pending, start=1):
        changed = dict(row)
        changed["order_status"] = "CANCELLED"
        changed["delivery_timestamp"] = ""
        changed["customer_rating"] = ""
        changed["updated_at"] = (
            max(_timestamp(row["updated_at"]), batch_start) + timedelta(days=index)
        ).isoformat(sep=" ")
        status_updates.append(changed)

    return {
        "customers": customer_changes,
        "restaurants": restaurant_changes,
        "food_items": food_changes,
        "new_orders": new_orders,
        "status_updates": status_updates,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--customers", type=int, default=3)
    parser.add_argument("--restaurants", type=int, default=1)
    parser.add_argument("--food-items", type=int, default=1)
    parser.add_argument("--new-orders", type=int, default=3)
    parser.add_argument("--status-updates", type=int, default=1)
    parser.add_argument("--seed", type=int, default=84)
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace existing change-batch CSVs; use only when explicitly intended.",
    )
    args = parser.parse_args()

    paths = {
        name: CHANGE_BATCH_DIR / relative_path for name, relative_path in OUTPUTS.items()
    }
    existing = [path for path in paths.values() if path.exists()]
    if existing and not args.overwrite:
        print(
            "Refusing to overwrite existing change batches: "
            + ", ".join(path.name for path in existing)
            + ". Re-run with --overwrite only if replacement is intended."
        )
        return 1

    try:
        seed_data = read_datasets(SEED_DATA_DIR)
        seed_issues = validate_datasets(seed_data)
        if seed_issues:
            for issue in seed_issues:
                print(issue)
            print("Baseline validation failed; no change batches were written.")
            return 1
        batches = generate_batches(
            seed_data,
            args.customers,
            args.restaurants,
            args.food_items,
            args.new_orders,
            args.status_updates,
            args.seed,
        )
    except (DatasetValidationError, ValueError) as exc:
        print(f"Change-batch generation failed: {exc}")
        return 1

    validation_groups = (
        {"customers": _frame("customers", batches["customers"])},
        {"restaurants": _frame("restaurants", batches["restaurants"])},
        {
            "restaurants": seed_data["restaurants"],
            "food_items": _frame("food_items", batches["food_items"]),
        },
        {
            "customers": _frame("customers", batches["customers"]),
            "restaurants": seed_data["restaurants"],
            "food_items": seed_data["food_items"],
            "orders": _frame("orders", batches["new_orders"]),
        },
        {
            "customers": seed_data["customers"],
            "restaurants": seed_data["restaurants"],
            "food_items": seed_data["food_items"],
            "orders": _frame("orders", batches["status_updates"]),
        },
    )
    validation_issues = [
        issue
        for group in validation_groups
        for issue in validate_datasets(group)
    ]
    if validation_issues:
        for issue in validation_issues:
            print(issue)
        print("Generated change batches failed validation; no files were written.")
        return 1

    for name, rows in batches.items():
        table = "orders" if name in {"new_orders", "status_updates"} else name
        path = paths[name]
        _write_csv(path, table, rows)
        print(f"Wrote {len(rows)} rows to {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
