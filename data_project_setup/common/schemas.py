"""Canonical FoodOrder source-table metadata, based on the numbered DDL."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ColumnSchema:
    name: str
    kind: str
    nullable: bool = True
    max_length: int | None = None
    precision: int | None = None
    scale: int | None = None


@dataclass(frozen=True)
class ForeignKey:
    column: str
    referenced_table: str
    referenced_column: str


@dataclass(frozen=True)
class TableSchema:
    name: str
    columns: tuple[ColumnSchema, ...]
    primary_key: str
    foreign_keys: tuple[ForeignKey, ...] = ()


TABLE_SCHEMAS = {
    "customers": TableSchema(
        name="customers",
        columns=(
            ColumnSchema("customer_id", "varchar", False, max_length=32),
            ColumnSchema("first_name", "varchar", max_length=100),
            ColumnSchema("last_name", "varchar", max_length=100),
            ColumnSchema("email", "varchar", max_length=255),
            ColumnSchema("phone", "varchar", max_length=40),
            ColumnSchema("city", "varchar", max_length=100),
            ColumnSchema("state", "varchar", max_length=100),
            ColumnSchema("customer_segment", "varchar", max_length=30),
            ColumnSchema("registration_date", "date"),
            ColumnSchema("updated_at", "timestamp", False),
        ),
        primary_key="customer_id",
    ),
    "restaurants": TableSchema(
        name="restaurants",
        columns=(
            ColumnSchema("restaurant_id", "varchar", False, max_length=32),
            ColumnSchema("restaurant_name", "varchar", max_length=200),
            ColumnSchema("cuisine_type", "varchar", max_length=80),
            ColumnSchema("city", "varchar", max_length=100),
            ColumnSchema("state", "varchar", max_length=100),
            ColumnSchema("restaurant_rating", "numeric", precision=3, scale=1),
            ColumnSchema("is_active", "boolean"),
            ColumnSchema("updated_at", "timestamp", False),
        ),
        primary_key="restaurant_id",
    ),
    "food_items": TableSchema(
        name="food_items",
        columns=(
            ColumnSchema("food_item_id", "varchar", False, max_length=32),
            ColumnSchema("restaurant_id", "varchar", False, max_length=32),
            ColumnSchema("item_name", "varchar", max_length=200),
            ColumnSchema("category", "varchar", max_length=80),
            ColumnSchema("unit_price", "numeric", precision=12, scale=2),
            ColumnSchema("is_vegetarian", "boolean"),
            ColumnSchema("is_available", "boolean"),
            ColumnSchema("updated_at", "timestamp", False),
        ),
        primary_key="food_item_id",
        foreign_keys=(ForeignKey("restaurant_id", "restaurants", "restaurant_id"),),
    ),
    "orders": TableSchema(
        name="orders",
        columns=(
            ColumnSchema("order_id", "varchar", False, max_length=40),
            ColumnSchema("customer_id", "varchar", False, max_length=32),
            ColumnSchema("restaurant_id", "varchar", False, max_length=32),
            ColumnSchema("food_item_id", "varchar", False, max_length=32),
            ColumnSchema("order_timestamp", "timestamp", False),
            ColumnSchema("quantity", "integer", False),
            ColumnSchema("unit_price", "numeric", False, precision=12, scale=2),
            ColumnSchema(
                "discount_amount", "numeric", False, precision=12, scale=2
            ),
            ColumnSchema("tax_amount", "numeric", False, precision=12, scale=2),
            ColumnSchema("delivery_fee", "numeric", False, precision=12, scale=2),
            ColumnSchema("payment_method", "varchar", max_length=30),
            ColumnSchema("order_status", "varchar", False, max_length=30),
            ColumnSchema("delivery_timestamp", "timestamp"),
            ColumnSchema("customer_rating", "numeric", precision=2, scale=1),
            ColumnSchema("updated_at", "timestamp", False),
        ),
        primary_key="order_id",
        foreign_keys=(
            ForeignKey("customer_id", "customers", "customer_id"),
            ForeignKey("restaurant_id", "restaurants", "restaurant_id"),
            ForeignKey("food_item_id", "food_items", "food_item_id"),
        ),
    ),
}

SUPPORTED_TABLES = tuple(TABLE_SCHEMAS)
LOAD_ORDER = ("customers", "restaurants", "food_items", "orders")
EXPECTED_INDEXES = {
    "orders": frozenset(
        {
            "ix_orders_updated_at",
            "ix_orders_customer_id",
            "ix_orders_restaurant_id",
        }
    ),
    "food_items": frozenset({"ix_food_items_restaurant_id"}),
}
EXPECTED_CHECKS = {
    "restaurants": frozenset({"restaurants_restaurant_rating_check"}),
    "food_items": frozenset({"food_items_unit_price_check"}),
    "orders": frozenset(
        {
            "orders_quantity_check",
            "orders_unit_price_check",
            "orders_discount_amount_check",
            "orders_tax_amount_check",
            "orders_delivery_fee_check",
            "orders_check",
            "orders_customer_rating_check",
            "orders_order_status_check",
        }
    ),
}
