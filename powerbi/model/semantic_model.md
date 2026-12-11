# Semantic model and field guide

## Core tables

### `food_order.gold.fact_orders`

The supplied model uses `unique_key='order_id'` and is intended to be one row per order. Relevant columns include:

- Identifiers: `order_key`, `order_id`, `customer_id`, `restaurant_id`, `food_item_id`
- Foreign keys: `customer_key`, `restaurant_key`, `food_item_key`, `order_date_key`
- Dates/status: `order_timestamp`, `order_status`
- Quantities and amounts: `quantity`, `unit_price`, `gross_item_amount`, `net_item_amount`, `discount_amount`, `tax_amount`, `delivery_fee`, `total_order_amount`
- Delivery/customer experience: `delivery_duration_minutes`, `customer_rating`

### `food_order.gold.dim_date`

`date_key`, `date_day`, `day_of_month`, `month_number`, `month_name`, `quarter_number`, `year_number`, `day_of_week`, `is_weekend`.

### `food_order.gold.dim_customers`

`customer_key`, `customer_id`, `first_name`, `last_name`, `email`, `phone`, `city`, `state`, `customer_segment`, `registration_date`, `effective_from`, `effective_to`, `is_current`.

### `food_order.gold.dim_restaurants`

The SQL adds `restaurant_key` to the full staging restaurant row. The supplied OBT confirms `restaurant_id`, `restaurant_name`, and `cuisine_type` are used downstream. Verify additional attributes from the actual deployed table.

### `food_order.gold.dim_food_items`

The SQL adds `food_item_key` to the full staging food-item row. The supplied OBT confirms `food_item_id`, `item_name`, and `category` are used downstream. Verify additional attributes from the actual deployed table.

## Suggested slicers

- Date: `dim_date[date_day]`, `year_number`, `quarter_number`, `month_name`
- Customer: `customer_segment`, `city`, `state`
- Restaurant: `restaurant_name`, `cuisine_type`
- Food item: `item_name`, `category`
- Order: `fact_orders[order_status]`

## Sorting

Sort `dim_date[month_name]` by `dim_date[month_number]`. If a year-month label is later added to the model, sort it by a numeric year-month key.

## Grain warning for food-item analysis

The current fact is one row per order and includes a single `food_item_id` and `quantity` per row. Item-level report measures therefore only describe the item represented by that row. If one order can include multiple food items, remodel with an order-line fact (one row per order item) before claiming complete basket-level item performance.
