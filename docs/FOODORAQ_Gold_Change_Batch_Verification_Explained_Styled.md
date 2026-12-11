<div align="center">

# 🥇 FOODORAQ

### Gold Change-Batch Verification, Explained

*A line-by-line walkthrough of the PySpark notebook that inspects the Gold layer after the pipeline has run.*

![Notebook](https://img.shields.io/badge/Notebook-PySpark-orange?style=for-the-badge)
![Layer](https://img.shields.io/badge/Layer-Gold-gold?style=for-the-badge&color=D4AF37)
![Mode](https://img.shields.io/badge/Mode-Read--only-informational?style=for-the-badge)

</div>

---

## 📑 Table of Contents

1. [📘 What this document explains](#1--what-this-document-explains)
2. [🗺️ Where this notebook fits](#2-️-where-this-notebook-fits)
3. [👤 Customer Type 2 — preserving history](#3--customer-type-2--preserving-history)
4. [🏪 Restaurant Type 1](#4--restaurant-type-1--overwrite-the-old-attributes)
5. [🍕 Food-item Type 1](#5--food-item-type-1--latest-attributes)
6. [🧾 New orders and a status update](#6--new-orders-and-an-order-status-update)
7. [🔗 Fact ⇄ customer join (surrogate key)](#7--fact--customer-join-using-the-surrogate-key)
8. [🔢 New-order count and uniqueness](#8--new-order-count-and-uniqueness)
9. [📊 Overall results](#9--overall-results)
10. [🚀 What to test next](#10--what-to-test-next)
11. [🧠 Final takeaway](#-final-takeaway)

---

## 1. 📘 What this document explains

This guide explains the uploaded Databricks notebook:

`gold_change_batch_verification_pyspark(1).ipynb`

The notebook checks whether selected historical change-batch results are visible in the FOODORAQ **Gold** tables after the **Neon → Databricks → dbt → Dagster** workflow has run.

> [!NOTE]
> It is a **read-only verification notebook**. It reads Gold tables with PySpark, filters and selects records, joins the fact table to the customer dimension, and displays the results. It does **not** upload CSV files, change Neon, run dbt, or materialize Dagster assets.

The examples and values below are taken from the notebook's saved code and outputs.

---

## 2. 🗺️ Where this notebook fits

```mermaid
flowchart TD
    A[📄 Historical change-batch CSVs] --> B[🐘 Neon PostgreSQL source tables]
    B --> C[🧱 Databricks Lakeflow Connect ingestion]
    C --> D[🗄️ food_order catalog / raw schema]
    D --> E[🔧 dbt: Bronze → Silver → Snapshots → Gold]
    E --> F[🎼 Dagster orchestrates the workflow]
    F --> G[🔎 Gold verification notebook ← YOU ARE HERE]
```

The notebook starts at the final step and reads four Gold tables:

| Gold table | Purpose |
|------------|---------|
| `food_order.gold.dim_customers` | Customer dimension with **Type 2** history |
| `food_order.gold.dim_restaurants` | Restaurant dimension |
| `food_order.gold.dim_food_items` | Food-item dimension |
| `food_order.gold.fact_orders` | Order-level fact table |

> [!IMPORTANT]
> Seeing the expected values in Gold is evidence that those values **reached** Gold. This notebook alone does not prove *which upstream task* moved them there. For that, also inspect the Databricks Job run, Dagster run, dbt run and dbt test results.

---

## 3. 👤 Customer Type 2 — preserving history

### 💡 What SCD Type 2 means

Suppose customer `C00001` lives in Kolkata and is `REGULAR`. Later the customer moves to Delhi and becomes `PREMIUM`.

| Strategy | What happens to the old values |
|----------|--------------------------------|
| **Type 1** | Overwritten |
| **Type 2** | The old version is **closed** and a **new version is inserted** |

### 🧑‍💻 The code

```python
from pyspark.sql import functions as F

customer = spark.table("food_order.gold.dim_customers")

customer = customer.filter(
    F.col("customer_id").isin("C00001", "C00002", "C00003")
)

customer = customer.select(
    "customer_id",
    "city",
    "state",
    "customer_segment",
    "effective_from",
    "effective_to",
    "is_current",
)

customer = customer.orderBy("customer_id", "effective_from")

display(customer)
```

### 🔍 What each part does

| Code | Meaning |
|------|---------|
| `from pyspark.sql import functions as F` | Imports PySpark SQL functions under the short name `F` |
| `spark.table("food_order.gold.dim_customers")` | Reads the Gold customer dimension as a DataFrame |
| `F.col("customer_id").isin(...)` | Keeps rows for the three test customers |
| `.select(...)` | Shows only the columns needed to inspect history |
| `.orderBy("customer_id", "effective_from")` | Sorts each customer's versions oldest → newest |
| `display(customer)` | Shows the result in the Databricks notebook |

### 📋 Actual output

| Customer | City | State | Segment | Effective from | Effective to | Current? |
|----------|------|-------|---------|----------------|--------------|:--------:|
| C00001 | Kolkata | West Bengal | REGULAR | 2024-11-23 09:00 | 2026-02-01 09:00 | ❌ No |
| C00001 | Delhi | Delhi | PREMIUM | 2026-02-01 09:00 | 9999-12-31 | ✅ Yes |
| C00002 | Delhi | Delhi | REGULAR | 2024-05-20 09:00 | 2026-02-02 09:00 | ❌ No |
| C00002 | Kolkata | West Bengal | REGULAR | 2026-02-02 09:00 | 9999-12-31 | ✅ Yes |
| C00003 | Kolkata | West Bengal | NEW | 2024-03-12 09:00 | 2026-02-03 09:00 | ❌ No |
| C00003 | Mumbai | Maharashtra | PREMIUM | 2026-02-03 09:00 | 9999-12-31 | ✅ Yes |

### 📖 How to read one customer's history (C00001)

1. The **first row** is the old version: Kolkata / West Bengal / REGULAR.
2. Its `effective_to` is set to `2026-02-01 09:00`.
3. `is_current = false` means that version is no longer current.
4. The **second row** is the new version: Delhi / Delhi / PREMIUM.
5. Its `effective_from` starts at the same change timestamp.
6. `effective_to = 9999-12-31` is the far-future end date used for the current version.
7. `is_current = true` marks the current version.

The same pattern appears for `C00002` and `C00003`.

> [!NOTE]
> **What this supports:** the Gold dimension contains two versions for each of these three customers, with one old row marked non-current and one new row marked current.
>
> **What it does not prove by itself:** that *every* customer in the dimension has exactly one current row. The notebook only filters these three IDs.

---

## 4. 🏪 Restaurant Type 1 — overwrite the old attributes

### 💡 What SCD Type 1 means

Type 1 keeps the **latest attribute values** and does not preserve a separate historical version in the dimension.

### 🧑‍💻 The code

```python
restaurant = spark.table("food_order.gold.dim_restaurants")

restaurant = restaurant.filter(
    F.col("restaurant_id") == "R001"
)

restaurant = restaurant.select(
    "restaurant_id",
    "restaurant_name",
    "cuisine_type",
    "updated_at"
)

display(restaurant)
```

### 🔍 Line by line

| Code | Meaning |
|------|---------|
| `spark.table(...)` | Reads the Gold restaurant dimension |
| `.filter(F.col("restaurant_id") == "R001")` | Keeps only restaurant R001 |
| `.select(...)` | Shows its ID, name, cuisine and update timestamp |
| `display(restaurant)` | Displays the selected row |

### 📋 Actual output

| Restaurant ID | Restaurant name | Cuisine | Updated at |
|---------------|-----------------|---------|------------|
| R001 | Lowe-dixon Kitchen - Updated | Modern Bengali | 2026-02-04 09:00 |

> [!WARNING]
> The notebook's written expectation says `Lowe-Dixon Kitchen - Updated`, while the saved output is `Lowe-dixon Kitchen - Updated`. The difference is **capitalization**. Check whether that case difference is intentional in the source change-batch CSV.

There is **one row** for R001 in this filtered output, which is consistent with a Type 1 update.

> [!CAUTION]
> This query only filters R001. It does not count every historical row for R001 in the whole table, so it is a useful **spot-check**, not a complete uniqueness test.

---

## 5. 🍕 Food-item Type 1 — latest attributes

### 🧑‍💻 The code

```python
food_item = spark.table("food_order.gold.dim_food_items")

food_item = food_item.filter(
    F.col("food_item_id") == "F0001"
)

food_item = food_item.select(
    "food_item_id",
    "restaurant_id",
    "item_name",
    "category",
    "unit_price",
    "updated_at",
)

display(food_item)
```

### 🔍 Line by line

| Code | Meaning |
|------|---------|
| `spark.table(...)` | Reads the Gold food-item dimension |
| `.filter(F.col("food_item_id") == "F0001")` | Keeps only food item F0001 |
| `.select(...)` | Shows identifying fields, revised attributes, price and timestamp |
| `display(food_item)` | Displays the result |

### 📋 Actual output

| Food item ID | Restaurant ID | Item name | Category | Unit price | Updated at |
|--------------|---------------|-----------|----------|-----------:|------------|
| F0001 | R001 | Pizza 1 - Revised | Chef Specials | **608.33** | 2026-02-04 10:00 |

This shows the revised values in Gold, consistent with Type 1 behaviour: the dimension presents the **latest** item name, category and price rather than a separate old version.

> [!TIP]
> The value `608.33` matters: the three test orders in the next section show this same unit price.

---

## 6. 🧾 New orders and an order-status update

### 🧑‍💻 The code

```python
orders = spark.table("food_order.gold.fact_orders")

orders = orders.filter(
    F.col("order_id").isin(
        "OTEST00001", "OTEST00002", "OTEST00003", "O00000003"
    )
)

orders = orders.select(
    "order_id",
    "customer_id",
    "restaurant_id",
    "food_item_id",
    "order_timestamp",
    "unit_price",
    "order_status",
    "customer_key",
    "restaurant_key",
    "food_item_key",
    "updated_at",
)

orders = orders.orderBy("order_id")

display(orders)
```

### 🔍 Line by line

| Code | Meaning |
|------|---------|
| `spark.table("food_order.gold.fact_orders")` | Reads the Gold order fact table |
| `.isin(...)` | Keeps the three test order IDs and existing order O00000003 |
| `.select(...)` | Shows business IDs, order details, status and dimension surrogate keys |
| `.orderBy("order_id")` | Sorts the selected orders by ID |
| `display(orders)` | Displays the records |

### 📋 Actual output

| Order ID | Customer | Restaurant | Food item | Unit price | Status | Customer key |
|----------|----------|------------|-----------|-----------:|:------:|-------------:|
| O00000003 | C00081 | R005 | F0035 | 477.53 | 🚫 CANCELLED | 81 |
| OTEST00001 | C00001 | R001 | F0001 | 608.33 | ✅ DELIVERED | 201 |
| OTEST00002 | C00002 | R001 | F0001 | 608.33 | ✅ DELIVERED | 202 |
| OTEST00003 | C00003 | R001 | F0001 | 608.33 | ✅ DELIVERED | 203 |

### ❓ What happened?

- `OTEST00001`, `OTEST00002` and `OTEST00003` appear as **three new test orders**.
- All three reference food item `F0001` and show the revised unit price `608.33`.
- Existing order `O00000003` appears with status **`CANCELLED`**, and its `updated_at` is `2026-02-05 09:00`.

> [!NOTE]
> The notebook does not show the *previous* status of `O00000003`, so the before-and-after transition can't be proven from this output alone. It only shows the current displayed value, `CANCELLED`.

---

## 7. 🔗 Fact ⇄ customer join using the surrogate key

> [!IMPORTANT]
> This is the **most important part** of the notebook.

### ❓ Why do we need this join?

The customer dimension holds **multiple rows per customer** because of SCD Type 2. For example, C00001:

| Customer ID | Customer key | City | Segment | Current? |
|-------------|-------------:|------|---------|:--------:|
| C00001 | 1 | Kolkata | REGULAR | ❌ No |
| C00001 | 201 | Delhi | PREMIUM | ✅ Yes |

| Key | What it identifies |
|-----|--------------------|
| 🏷️ **`customer_id`** (business key) | The real-world customer. Stays the same across versions |
| 🔑 **`customer_key`** (surrogate key) | One particular **version** of that customer |

A fact row must point to the correct dimension version. That is why the notebook joins on `customer_key`.

### 🧑‍💻 The exact PySpark code

```python
orders = spark.table(
    "food_order.gold.fact_orders"
).alias("orders")

customers = spark.table(
    "food_order.gold.dim_customers"
).alias("customers")

order_customer = orders.join(
    customers,
    orders["customer_key"] == customers["customer_key"],
)

order_customer = order_customer.filter(
    orders["order_id"].like("OTEST%")
)

order_customer = order_customer.select(
    orders["order_id"].alias("order_id"),
    orders["customer_id"].alias("customer_id"),
    orders["customer_key"].alias("customer_key"),
    customers["city"].alias("city"),
    customers["state"].alias("state"),
    customers["customer_segment"].alias("customer_segment"),
    customers["effective_from"].alias("effective_from"),
    customers["is_current"].alias("is_current"),
)

order_customer = order_customer.orderBy("order_id")

display(order_customer)
```

### 🧩 Understand it piece by piece

#### 1️⃣ Read the fact table and give it an alias

```python
orders = spark.table("food_order.gold.fact_orders").alias("orders")
```

`.alias("orders")` gives the DataFrame a short name so columns can be referenced clearly, like `orders["customer_key"]` and `orders["order_id"]`.

#### 2️⃣ Read the customer dimension and give it an alias

```python
customers = spark.table("food_order.gold.dim_customers").alias("customers")
```

This reads the customer dimension including its historical and current versions. The alias makes it clear which columns come from the customer table.

#### 3️⃣ Perform the join

```python
order_customer = orders.join(
    customers,
    orders["customer_key"] == customers["customer_key"],
)
```

> *For each order, find the customer-dimension row whose `customer_key` equals the `customer_key` stored in that order.*

It does **not** join on `customer_id`.

#### 4️⃣ Keep only the three test orders

```python
order_customer = order_customer.filter(orders["order_id"].like("OTEST%"))
```

`like("OTEST%")` selects order IDs beginning with `OTEST`. The `%` means any characters after that prefix. This excludes `O00000003` and other non-test orders from this particular check.

#### 5️⃣ Select the output columns

This combines order ID and customer identifiers from the **fact** table with city, state, segment and history information from the **customer dimension**. `.alias(...)` gives the output columns clear names.

#### 6️⃣ Sort and display

`orderBy("order_id")` sorts the three test orders, and `display(...)` shows the joined result.

### 🧮 Work one join manually: `OTEST00001`

**Fact table row:**

| order_id | customer_id | customer_key |
|----------|-------------|-------------:|
| OTEST00001 | C00001 | 201 |

**Customer dimension rows:**

| customer_id | customer_key | city | state | segment | Current? |
|-------------|-------------:|------|-------|---------|:--------:|
| C00001 | 1 | Kolkata | West Bengal | REGULAR | ❌ No |
| C00001 | 201 | Delhi | Delhi | PREMIUM | ✅ Yes |

**Join condition:** `orders["customer_key"] == customers["customer_key"]`

```text
201 == 1      → False ❌
201 == 201    → True  ✅
```

Only the row with key `201` matches, so the result is:

| Order ID | Customer ID | Customer key | City | State | Segment | Current? |
|----------|-------------|-------------:|------|-------|---------|:--------:|
| OTEST00001 | C00001 | 201 | Delhi | Delhi | PREMIUM | ✅ Yes |

The old Kolkata version is **not** joined to this fact row because its surrogate key is `1`, not `201`.

### 📋 The same process for all three test orders

| Order ID | Fact customer key | Matching dimension version | City | Segment |
|----------|------------------:|----------------------------|------|---------|
| OTEST00001 | 201 | C00001 / key 201 | Delhi | PREMIUM |
| OTEST00002 | 202 | C00002 / key 202 | Kolkata | REGULAR |
| OTEST00003 | 203 | C00003 / key 203 | Mumbai | PREMIUM |

### 🏢 Why this matters in a real data warehouse

Imagine joining only on `customer_id`. For C00001 the dimension has **two rows**, so a business-key join could match both versions. One order could appear more than once and pick up the wrong customer attributes.

Joining on the **surrogate key** pinpoints the exact customer version referenced by the fact row.

> [!NOTE]
> The join does **not** filter `is_current = true`, and doesn't need to for these three test orders. Their fact rows already contain the new versions' surrogate keys, and those dimension rows happen to be current. Historical orders can correctly join to *older* versions when their fact rows store those older surrogate keys.

---

## 8. 🔢 New-order count and uniqueness

### 🧑‍💻 The code

```python
orders = spark.table("food_order.gold.fact_orders")

new_orders = orders.filter(
    F.col("order_id").like("OTEST%")
)

order_counts = new_orders.agg(
    F.count("*").alias("batch_rows"),
    F.countDistinct("order_id").alias("distinct_orders"),
)

display(order_counts)
```

### 🔍 Line by line

| Code | Meaning |
|------|---------|
| `spark.table(...)` | Reads the Gold fact table |
| `.filter(F.col("order_id").like("OTEST%"))` | Keeps test orders whose IDs begin with OTEST |
| `F.count("*")` | Counts all rows in the filtered result |
| `F.countDistinct("order_id")` | Counts distinct order IDs |
| `.alias("batch_rows")` / `.alias("distinct_orders")` | Names the two output columns |
| `display(order_counts)` | Displays the aggregate result |

### 📋 Actual output

| batch_rows | distinct_orders |
|-----------:|----------------:|
| **3** | **3** |

This means:

- There are **three rows** whose order IDs begin with `OTEST`.
- There are **three distinct order IDs** among them.
- No duplicate order ID exists within this selected test-order subset.

> [!WARNING]
> **What this test does not prove:** it does not prove that rerunning the pipeline is idempotent. It only checks the current filtered result. To test idempotency, run the same source batch and pipeline again, then compare counts and customer history before and after. Counts and versions should not grow unexpectedly.

---

## 9. 📊 Overall results

| Area | What the notebook displays | Interpretation |
|------|----------------------------|----------------|
| 👤 Customer Type 2 | Two versions each for C00001, C00002, C00003 | Historical and current versions are present |
| 🏪 Restaurant Type 1 | Updated R001 attributes | Latest restaurant values are present |
| 🍕 Food-item Type 1 | Updated F0001 name, category and price | Latest food-item values are present |
| 🧾 New orders | OTEST00001–OTEST00003 | Three test orders are present in Gold |
| 🚫 Order status update | O00000003 is CANCELLED | The displayed fact row has the changed status |
| 🔗 Surrogate-key relationship | Fact rows join to keys 201, 202, 203 | Test orders point to the expected customer versions |
| 🔢 New-order uniqueness | 3 rows and 3 distinct order IDs | No duplicate ID in this selected subset |

### 🏁 Overall conclusion

The saved Gold outputs are **consistent with the expected change-batch results for the selected records**:

- ✅ Customer Type 2 history is visible for the three selected customers.
- ✅ Restaurant and food-item latest values are visible.
- ✅ Three test orders are visible.
- ✅ The selected existing order displays `CANCELLED`.
- ✅ The test orders join to the expected customer dimension versions through surrogate keys.
- ✅ The three selected test orders have unique IDs.

> [!IMPORTANT]
> This is a strong **targeted Gold-layer verification**, but it is **not** a complete proof of every change batch or every record in the project.

---

## 10. 🚀 What to test next

| Next check | Why it matters |
|------------|----------------|
| Exactly one current customer version for every customer | Confirms the SCD Type 2 current-row rule across the full dimension |
| No duplicate `order_id` across the entire fact table | Checks uniqueness beyond only the OTEST subset |
| No fact rows with missing dimension keys | Checks referential integrity |
| Every fact surrogate key matches a dimension row | Confirms fact-to-dimension relationships |
| Re-run the same change batches | Tests idempotency and duplicate prevention |
| Compare before/after counts and customer versions | Shows whether reruns create unexpected rows |
| Inspect dbt test results | Confirms configured dbt tests actually passed |
| Inspect Databricks and Dagster run history | Confirms upstream execution, not just final values |

### 🧪 Example: exactly one current customer version

```python
from pyspark.sql import functions as F

customers = spark.table("food_order.gold.dim_customers")

current_counts = (
    customers
    .filter(F.col("is_current") == True)
    .groupBy("customer_id")
    .agg(F.count("*").alias("current_versions"))
)

display(
    current_counts.filter(F.col("current_versions") != 1)
)
```

**Expected:** an empty result set. Any returned customer has zero or multiple current versions.

### 🧪 Example: duplicate order IDs across all Gold facts

```python
orders = spark.table("food_order.gold.fact_orders")

duplicates = (
    orders
    .groupBy("order_id")
    .agg(F.count("*").alias("row_count"))
    .filter(F.col("row_count") > 1)
)

display(duplicates)
```

**Expected:** an empty result set.

### 🧪 Example: missing customer dimension matches

```python
orders = spark.table("food_order.gold.fact_orders").alias("o")
customers = spark.table("food_order.gold.dim_customers").alias("c")

unmatched = orders.join(
    customers,
    F.col("o.customer_key") == F.col("c.customer_key"),
    "left_anti"
)

display(unmatched)
```

**Expected:** an empty result set if every fact customer key has a matching dimension row.

---

## 🧠 Final takeaway

Think of the notebook as the **final inspection** after the pipeline has run:

| Tool | Role |
|------|------|
| 🐘 **Neon** | Where the source changes are applied |
| 🧱 **Databricks Lakeflow Connect** | Ingests the source data |
| 🔧 **dbt** | Builds the transformed dimensions and facts |
| 🎼 **Dagster** | Orchestrates the workflow |
| 🔎 **This PySpark notebook** | Checks whether selected expected business results are visible in Gold |

> [!TIP]
> The most important concept here is the **customer surrogate-key join**. It shows how an order points to the *exact historical version* of a customer, instead of ambiguously joining to every version of that customer.

<div align="center">

*Built for FOODORAQ · Neon → Databricks → dbt → Dagster → Gold*

</div>
