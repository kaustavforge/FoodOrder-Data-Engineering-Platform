# Recommended Power BI report pages

Build pages from the Gold star schema and the supplied DAX measures. Start with the Executive Overview and add the other pages only after validating the semantic model.

## 1. Executive Overview

**Purpose:** Give a manager a quick view of order volume, fulfilment and delivered revenue.

- KPI cards: Total Orders, Delivered Orders, Cancelled Orders, Cancellation Rate, Delivered Order Value, Delivered AOV.
- Trend: delivered sales by date/month.
- Breakdown: orders by `order_status`.
- Slicers: date, city/state, restaurant, cuisine type.

## 2. Order Analytics

**Purpose:** Understand order volume and status patterns.

- Orders by day/month.
- Orders by status.
- Delivered vs cancelled orders.
- Slicers: date, order status, restaurant, customer segment.

## 3. Sales & Trends

**Purpose:** Track delivered sales and compare periods.

- Delivered Order Value.
- Delivered Sales MTD and YTD.
- Previous-year delivered sales and YoY growth.
- Sales trend by month and year.

## 4. Restaurant Performance

**Purpose:** Compare restaurant results.

- Delivered sales and delivered orders by restaurant.
- AOV and average delivery minutes.
- Average customer rating (where ratings exist).
- Breakdowns by `restaurant_name` and `cuisine_type`.

## 5. Customer Analytics

**Purpose:** Understand current customer base and delivered-order activity.

- Current Customers.
- Customers with Delivered Orders.
- Delivered Revenue per Customer.
- Breakdowns by `customer_segment`, `city`, and `state`.
- For SCD Type 2 history, use customer version attributes and effective dates carefully; facts relate to a particular version through `customer_key`.

## 6. Food Item Performance

**Purpose:** Compare food items represented in the current order fact.

- Delivered quantity.
- Delivered sales and delivered order count by item/category.
- Add a visible note or tooltip explaining the current one-item-per-order fact grain if orders can contain multiple items.

## Report design notes

- Use consistent date slicers across pages.
- Keep KPI definitions consistent with `dax/foodorder_measures.dax`.
- Use SQL reconciliation queries before publishing.
- Avoid mixing fact-level and aggregate-table measures in the same visual unless their grains and relationships are deliberately designed.
