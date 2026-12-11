# Power BI build checklist

- [ ] Run the Dagster full pipeline and confirm Gold materializations.
- [ ] Confirm the catalog is `food_order` and schema is `gold` in Databricks.
- [ ] Connect Power BI Desktop to the Databricks SQL Warehouse.
- [ ] Load `fact_orders`, `dim_date`, `dim_customers`, `dim_restaurants`, `dim_food_items`.
- [ ] Create the four one-to-many relationships from `relationships.md`.
- [ ] Mark `dim_date[date_day]` as the date column.
- [ ] Sort `month_name` by `month_number`.
- [ ] Create base measures from `foodorder_measures.dax`.
- [ ] Add time intelligence measures after testing the date relationship.
- [ ] Add customer, delivery, restaurant and food-item measures as needed.
- [ ] Run the SQL validation scripts and reconcile totals.
- [ ] Build the Executive Overview page.
- [ ] Build additional report pages from `reports/report_pages.md`.
- [ ] Validate filters, totals, historical customer versions and item-level grain.
