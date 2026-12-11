# Power BI semantic model relationships

Build a star schema from the Gold tables. The relationship keys below are verified in the supplied `fact_orders.sql` and dimension SQL files.

| One-side table/column | Many-side table/column | Cardinality | Cross-filter direction |
|---|---|---|---|
| `dim_date[date_key]` | `fact_orders[order_date_key]` | One-to-many | Single (dimension → fact) |
| `dim_customers[customer_key]` | `fact_orders[customer_key]` | One-to-many | Single (dimension → fact) |
| `dim_restaurants[restaurant_key]` | `fact_orders[restaurant_key]` | One-to-many | Single (dimension → fact) |
| `dim_food_items[food_item_key]` | `fact_orders[food_item_key]` | One-to-many | Single (dimension → fact) |

## Date setup

- Mark `dim_date` as the date table using `dim_date[date_day]`.
- Sort `dim_date[month_name]` by `dim_date[month_number]`.
- Use `date_day` for date slicers and time-intelligence measures.
- Keep the date relationship active. The fact model stores `order_date_key` as an integer in `yyyyMMdd` format.

## Customer SCD Type 2 setup

- Join facts to customer versions through `customer_key`, not just `customer_id`.
- `customer_id` is the natural/business key and can appear on report visuals when useful.
- `customer_key` identifies a particular historical customer version.
- `is_current`, `effective_from`, and `effective_to` support current-state and history analysis.

## Model hygiene

- Hide technical surrogate keys from report consumers if they do not need to build relationships manually; do not delete the columns or relationships.
- Keep one-to-many relationships with single-direction filtering as the default.
- Avoid creating a second active relationship from `dim_date` to a different fact date unless the model explicitly needs role-playing dates.
- Validate that the dimension key columns are unique before assuming one-to-many relationships.

## Tables not needed in the first semantic model

Do not load `obt_order_analytics` and all aggregate tables into the initial model by default. The fact and dimensions already support the main analysis. Add OBT/aggregate tables only for a specific performance or reporting requirement, and document their grain and relationships to avoid duplicate totals or ambiguous filter paths.
