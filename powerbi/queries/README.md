# Running Gold validation SQL

Run these scripts in Databricks SQL against the `food_order.gold` schema after the Gold models materialize.

- `gold_validation_queries.sql`: original KPI summary, fact grain and current SCD2 version checks supplied with the project.
- `fact_orders_grain.sql`: fact uniqueness by `order_id`.
- `foreign_key_validation.sql`: fact-to-dimension foreign key integrity.
- `date_dimension_validation.sql`: date count, bounds and uniqueness.
- `customer_history_validation.sql`: one current SCD2 version and no overlapping effective intervals.
- `order_status_validation.sql`: accepted status list.
- `gold_null_checks.sql`: null checks for critical fact fields.

All exception-style validation queries should return zero rows. The KPI summary query is a reconciliation query and intentionally returns one row of aggregate values.

The SQL is grounded in the supplied Gold model definitions; confirm the deployed schema if the project SQL changes.
