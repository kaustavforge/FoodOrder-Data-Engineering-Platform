"""Generate synthetic baseline CSVs without replacing existing datasets."""

from __future__ import annotations

import argparse
import csv
import random
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

from faker import Faker
import pandas as pd

from data_project_setup.common.schemas import LOAD_ORDER, TABLE_SCHEMAS
from data_project_setup.common.validation import validate_datasets
from data_project_setup.config import SEED_DATA_DIR

CITIES = (
    ("Kolkata", "West Bengal"),
    ("Delhi", "Delhi"),
    ("Mumbai", "Maharashtra"),
    ("Bengaluru", "Karnataka"),
    ("Chennai", "Tamil Nadu"),
    ("Hyderabad", "Telangana"),
)
CUISINES = ("INDIAN", "CHINESE", "ITALIAN", "MEXICAN", "THAI", "CONTINENTAL")
CATEGORIES = ("STARTER", "MAIN", "DESSERT", "BEVERAGE")
SEGMENTS = ("NEW", "REGULAR", "PREMIUM")
PAYMENT_METHODS = ("CASH", "CARD", "UPI", "WALLET")
ORDER_STATUSES = ("DELIVERED", "CANCELLED", "PENDING")
CENT = Decimal("0.01")


def _format_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.isoformat(sep=" ")
    if isinstance(value, (date, time)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, bool):
        return str(value).lower()
    return str(value)


def _write_csv(path: Path, table: str, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    columns = [column.name for column in TABLE_SCHEMAS[table].columns]
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(
            {column: _format_value(row.get(column)) for column in columns}
            for row in rows
        )


def generate_datasets(
    customers: int,
    restaurants: int,
    food_items: int,
    orders: int,
    seed: int,
) -> dict[str, list[dict[str, Any]]]:
    if min(customers, restaurants, food_items, orders) < 0:
        raise ValueError("Row counts cannot be negative")
    if restaurants == 0 and food_items:
        raise ValueError("At least one restaurant is required when generating food items")
    if customers == 0 and orders:
        raise ValueError("At least one customer is required when generating orders")
    if food_items == 0 and orders:
        raise ValueError("At least one food item is required when generating orders")

    rng = random.Random(seed)
    fake = Faker("en_IN")
    fake.seed_instance(seed)
    today = date.today()

    customer_rows: list[dict[str, Any]] = []
    for index in range(1, customers + 1):
        registration_date = today - timedelta(days=rng.randint(30, 1200))
        city, state = rng.choice(CITIES)
        customer_rows.append(
            {
                "customer_id": f"C{index:05d}",
                "first_name": fake.first_name(),
                "last_name": fake.last_name(),
                "email": f"customer{index}@example.com",
                "phone": f"+9199{index:08d}",
                "city": city,
                "state": state,
                "customer_segment": rng.choice(SEGMENTS),
                "registration_date": registration_date,
                "updated_at": datetime.combine(registration_date, time.min),
            }
        )

    restaurant_rows: list[dict[str, Any]] = []
    for index in range(1, restaurants + 1):
        city, state = rng.choice(CITIES)
        restaurant_rows.append(
            {
                "restaurant_id": f"R{index:03d}",
                "restaurant_name": fake.company()[:200],
                "cuisine_type": rng.choice(CUISINES),
                "city": city,
                "state": state,
                "restaurant_rating": Decimal(
                    str(rng.randint(25, 50) / 10)
                ).quantize(Decimal("0.1")),
                "is_active": rng.choice((True, True, True, False)),
                "updated_at": datetime.combine(today, time.min),
            }
        )

    food_rows: list[dict[str, Any]] = []
    for index in range(1, food_items + 1):
        restaurant = rng.choice(restaurant_rows)
        food_rows.append(
            {
                "food_item_id": f"F{index:04d}",
                "restaurant_id": restaurant["restaurant_id"],
                "item_name": fake.unique.word().title()[:200],
                "category": rng.choice(CATEGORIES),
                "unit_price": Decimal(rng.randint(5000, 100000)) / 100,
                "is_vegetarian": rng.choice((True, False)),
                "is_available": rng.choice((True, True, True, False)),
                "updated_at": datetime.combine(today, time.min),
            }
        )

    order_rows: list[dict[str, Any]] = []
    order_start = today - timedelta(days=365)
    latest_order_date = today - timedelta(days=1)
    for index in range(1, orders + 1):
        customer = rng.choice(customer_rows)
        food_item = rng.choice(food_rows)
        restaurant = next(
            row
            for row in restaurant_rows
            if row["restaurant_id"] == food_item["restaurant_id"]
        )
        earliest_order_date = max(order_start, customer["registration_date"])
        available_days = (latest_order_date - earliest_order_date).days
        order_time = datetime.combine(
            earliest_order_date + timedelta(days=rng.randint(0, available_days)),
            time(hour=rng.randrange(24), minute=rng.randrange(60)),
        )
        quantity = rng.randint(1, 5)
        unit_price = food_item["unit_price"]
        gross = quantity * unit_price
        discount_rate = rng.choice(
            (Decimal("0"), Decimal("0.05"), Decimal("0.10"), Decimal("0.15"))
        )
        discount = (gross * discount_rate).quantize(CENT)
        tax = ((gross - discount) * Decimal("0.05")).quantize(CENT)
        status = rng.choice(ORDER_STATUSES)
        delivery_time = (
            order_time + timedelta(minutes=rng.randint(25, 90))
            if status == "DELIVERED"
            else None
        )
        order_rows.append(
            {
                "order_id": f"O{index:08d}",
                "customer_id": customer["customer_id"],
                "restaurant_id": restaurant["restaurant_id"],
                "food_item_id": food_item["food_item_id"],
                "order_timestamp": order_time,
                "quantity": quantity,
                "unit_price": unit_price,
                "discount_amount": discount,
                "tax_amount": tax,
                "delivery_fee": Decimal(rng.choice((20, 30, 40, 50))).quantize(CENT),
                "payment_method": rng.choice(PAYMENT_METHODS),
                "order_status": status,
                "delivery_timestamp": delivery_time,
                "customer_rating": (
                    Decimal(rng.randint(1, 5)).quantize(Decimal("0.1"))
                    if status == "DELIVERED"
                    else None
                ),
                "updated_at": delivery_time or order_time,
            }
        )

    return {
        "customers": customer_rows,
        "restaurants": restaurant_rows,
        "food_items": food_rows,
        "orders": order_rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--customers", type=int, default=200)
    parser.add_argument("--restaurants", type=int, default=15)
    parser.add_argument("--food-items", type=int, default=60)
    parser.add_argument("--orders", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace existing seed CSVs; use only when explicitly intended.",
    )
    args = parser.parse_args()

    output_paths = {
        table: SEED_DATA_DIR / f"{table}.csv" for table in LOAD_ORDER
    }
    existing = [path for path in output_paths.values() if path.exists()]
    if existing and not args.overwrite:
        print(
            "Refusing to overwrite existing seed CSVs: "
            + ", ".join(path.name for path in existing)
            + ". Re-run with --overwrite only if replacement is intended."
        )
        return 1

    try:
        datasets = generate_datasets(
            args.customers,
            args.restaurants,
            args.food_items,
            args.orders,
            args.seed,
        )
    except ValueError as exc:
        parser.error(str(exc))
    frames = {
        table: pd.DataFrame(
            rows,
            columns=[column.name for column in TABLE_SCHEMAS[table].columns],
        )
        for table, rows in datasets.items()
    }
    issues = validate_datasets(frames)
    if issues:
        for issue in issues:
            print(issue)
        print("Generated data failed validation; no CSVs were written.")
        return 1

    for table in LOAD_ORDER:
        _write_csv(output_paths[table], table, datasets[table])
        print(f"Wrote {len(datasets[table])} rows to {output_paths[table]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
