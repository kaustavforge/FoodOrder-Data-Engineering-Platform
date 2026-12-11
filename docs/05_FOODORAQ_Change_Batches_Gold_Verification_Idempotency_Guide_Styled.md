<div align="center">

# 🍽️ FOODORAQ

### Change Batches · Gold Verification · Idempotency

*A practical guide to proving that your pipeline applies changes correctly, and stays stable when you rerun it.*

![Stage](https://img.shields.io/badge/Stage-Change%20Batches%20→%20Gold-blue?style=for-the-badge)
![SCD](https://img.shields.io/badge/SCD-Type%201%20%2B%20Type%202-purple?style=for-the-badge)
![Check](https://img.shields.io/badge/Test-Idempotency-success?style=for-the-badge)

</div>

---

## 📑 Table of Contents

1. [🎯 What this stage proves](#1--what-this-stage-proves)
2. [🔄 What was changed](#2--what-was-changed)
3. [🛤️ End-to-end sequence](#3-️-end-to-end-sequence)
4. [📓 Notebook 1 — Change-batch verification](#4--notebook-1--change-batch-verification)
5. [🔁 Notebook 2 — Idempotency check](#5--notebook-2--idempotency-check)
6. [📊 Results from the supplied outputs](#6--results-from-the-supplied-outputs)
7. [🚧 What the notebooks do not do](#7--what-the-notebooks-do-not-do)
8. [✅ Quick run checklist](#8--quick-run-checklist)
9. [🧠 Final understanding](#9--final-understanding)

---

## 1. 🎯 What this stage proves

FOODORAQ can process prepared change batches, apply the intended **Type 1** and **Type 2** changes, build the **Gold** layer, and keep the tested Gold results stable when Dagster/dbt is rerun without changing the source data.

Two separate things are being checked:

| # | Test | Question it answers |
|---|------|---------------------|
| 1️⃣ | **Change-batch verification** | Did the pipeline correctly apply the changes? |
| 2️⃣ | **Idempotency verification** | Did rerunning the pipeline with the *same* source data leave the tested Gold results unchanged? |

> [!NOTE]
> These two tests are related, but they are **not the same test**.

---

## 2. 🔄 What was changed

### 🗂️ Overview

| Entity | Change type | Test records | Expected behaviour |
|--------|-------------|--------------|--------------------|
| 👤 **Customers** | SCD **Type 2** | `C00001`, `C00002`, `C00003` | Preserve the old customer version and create a new current version |
| 🏪 **Restaurants** | SCD **Type 1** | `R001` | Update the existing record. No Type 2 history row |
| 🍕 **Food items** | SCD **Type 1** | `F0001` | Update the existing record. No Type 2 history row |
| 🧾 **Orders** | Incremental fact changes | `OTEST00001`–`OTEST00003` and `O00000003` | Add the three test orders and reflect the `CANCELLED` status update |

### 👤 Customer Type 2 changes

| Customer | Previous values | ➜ | New current values |
|----------|-----------------|---|--------------------|
| `C00001` | Kolkata / West Bengal / `REGULAR` | ➜ | Delhi / Delhi / `PREMIUM` |
| `C00002` | Delhi / Delhi / `REGULAR` | ➜ | Kolkata / West Bengal / `REGULAR` |
| `C00003` | Kolkata / West Bengal / `NEW` | ➜ | Mumbai / Maharashtra / `PREMIUM` |

For each customer, the previous version stays in the dimension with `is_current = false`. The new version has `is_current = true`, its new effective start timestamp, and the open-ended effective-to date.

### 🏪 Restaurant Type 1 change

| Field | Value |
|-------|-------|
| Restaurant | `R001` |
| Updated name in Gold | `Lowe-dixon Kitchen - Updated` |
| Cuisine | `Modern Bengali` |

> Type 1 means the Gold dimension holds the **updated row** rather than a separate historical version.

### 🍕 Food-item Type 1 change

| Field | Value |
|-------|-------|
| Food item | `F0001` |
| Restaurant | `R001` |
| Item name | `Pizza 1 - Revised` |
| Category | `Chef Specials` |
| Unit price | `608.33` |

### 🧾 Order changes

| Order | Expected result |
|-------|-----------------|
| `OTEST00001`, `OTEST00002`, `OTEST00003` | Unit price `608.33`, status `DELIVERED` |
| `O00000003` (existing) | Status shows `CANCELLED` |

---

## 3. 🛤️ End-to-end sequence

```mermaid
flowchart LR
    A[📦 Prepared<br/>change batches] --> B[🐘 Neon<br/>source updates]
    B --> C[🧱 Databricks<br/>ingestion]
    C --> D[📸 dbt snapshot<br/>+ transformations]
    D --> E[🎼 Dagster / dbt<br/>pipeline]
    E --> F[🥇 Gold<br/>verification]
    F --> G[🔁 Rerun with<br/>unchanged source]
    G --> H[✅ Idempotency<br/>verification]
```

### Steps

1. **📦 Prepare the change batches.** Use the prepared customer, restaurant, food-item and order change records. Don't generate another batch if the supplied one is already the one being tested.
2. **📸 Preserve the initial customer history.** The initial dbt snapshot must exist *before* customer changes are applied, so earlier values can be retained for SCD Type 2.
3. **🐘 Apply the source changes in Neon.** Follow the project's change-batch process.
4. **🧱 Ingest the updated source data into Databricks.** Use the configured ingestion workflow so records reach the raw/landing and Bronze path.
5. **📸 Run the dbt snapshot after the customer changes are available.** This captures the changed customer state and preserves the previous version.
6. **🎼 Run the Dagster/dbt pipeline.** Let Bronze views, Silver transformations, snapshots, Gold dimensions, the fact table and downstream models/tests complete in order.
7. **🔎 Confirm the run completed.** Check the Dagster run and dbt test results *before* starting notebook verification.

> [!WARNING]
> Do **not** apply the same change batch again just to perform the idempotency rerun. The idempotency test requires **unchanged source data**.

---

## 4. 📓 Notebook 1 — Change-batch verification

**Notebook:** `gold_change_batch_verification_pyspark`

**Purpose:** Verify that the change batches were reflected correctly in the Gold layer. Run it after the change-batch pipeline has completed.

### The six checks

| # | Section | Reads / checks | Expected result |
|---|---------|----------------|-----------------|
| 1 | 👤 Customer Type 2 history | `food_order.gold.dim_customers` for C00001–C00003 | Six rows: old + new version per customer; one current version each |
| 2 | 🏪 Restaurant Type 1 update | `food_order.gold.dim_restaurants` for R001 | One updated row; `Modern Bengali` cuisine |
| 3 | 🍕 Food-item Type 1 update | `food_order.gold.dim_food_items` for F0001 | One updated row; `Pizza 1 - Revised`, `Chef Specials`, `608.33` |
| 4 | 🧾 Orders in the fact table | `food_order.gold.fact_orders` for the three test orders and O00000003 | Three delivered test orders and the cancelled order |
| 5 | 🔗 Fact-to-customer relationship | Join fact to customer dimension on `customer_key` | Each test order joins to the intended current customer version |
| 6 | 🔢 New-order count & uniqueness | Rows with order IDs beginning `OTEST` | `batch_rows = 3`, `distinct_orders = 3` |

### 🔑 Key values visible in the output

| Order | Customer | Customer key | Current customer version |
|-------|----------|-------------:|--------------------------|
| `OTEST00001` | C00001 | **201** | Delhi / Delhi / PREMIUM |
| `OTEST00002` | C00002 | **202** | Kolkata / West Bengal / REGULAR |
| `OTEST00003` | C00003 | **203** | Mumbai / Maharashtra / PREMIUM |

> [!NOTE]
> The notebook is **read-only**. Its PySpark cells select, filter, join and display Gold data. They do not apply the source changes.

> [!TIP]
> **After running it:** keep the notebook output as your **reference** for the next comparison. Don't change the source data after capturing it.

---

## 5. 🔁 Notebook 2 — Idempotency check

**Notebook:** `gold_idempotency_after`

**Purpose:** Recheck the same Gold results after rerunning Dagster/dbt with unchanged source data.

It repeats the same six focused Gold checks. That is intentional: the same records and columns must be inspected before and after the rerun.

### ▶️ Correct execution order

| Step | Action |
|:----:|--------|
| 1 | Run `gold_change_batch_verification_pyspark` and **retain its six outputs** |
| 2 | **Do not** edit Neon data, apply another change batch, or change the source in any way |
| 3 | Rerun the Dagster job that runs the configured dbt pipeline |
| 4 | Wait for the run and its configured tests to complete |
| 5 | Run `gold_idempotency_after` |
| 6 | Compare each of its six outputs with the matching output from Notebook 1 |

### 🔍 What to compare

| Area | Should be identical |
|------|---------------------|
| 👤 Customer history | Same six versions, values, effective dates and current flags |
| 🏪 Restaurant | Same R001 name, cuisine and update timestamp |
| 🍕 Food item | Same F0001 name, category, price and update timestamp |
| 🧾 Orders | Same four selected orders, statuses, prices, keys and timestamps |
| 🔗 Fact/customer join | Same three order-to-customer-key mappings and customer attributes |
| 🔢 Order counts | Still three rows and three distinct test order IDs |

If these displayed results are identical, the tested records and attributes remained stable across the rerun.

---

## 6. 📊 Results from the supplied outputs

| Check | First notebook | After-rerun notebook | Comparison |
|-------|----------------|----------------------|:----------:|
| 👤 Customer SCD Type 2 | Six rows for three customers | Same six rows and values | ✅ Match |
| 🏪 Restaurant R001 | Updated name and cuisine | Same name and cuisine | ✅ Match |
| 🍕 Food item F0001 | Revised item, category and price | Same item, category and price | ✅ Match |
| 🧾 Selected fact orders | Four selected rows | Same four rows | ✅ Match |
| 🔗 Fact/customer join | Keys 201, 202, 203 map to expected current versions | Same mappings and attributes | ✅ Match |
| 🔢 Test-order count | 3 rows / 3 distinct IDs | 3 rows / 3 distinct IDs | ✅ Match |

> [!IMPORTANT]
> **Interpretation:** the supplied outputs show no visible difference in the selected records and attributes after the rerun. This is a successful **focused, manual idempotency check** for the records and columns inspected.
>
> It is **not** a full-table equality test. The six sections inspect selected customers, one restaurant, one food item, selected orders, their customer joins and the test-order count. They do not compare every row and every column in all four Gold tables.

---

## 7. 🚧 What the notebooks do not do

| ❌ Does **not** | Clarification |
|----------------|---------------|
| Apply change batches | The change-batch notebook only verifies Gold *after* the pipeline processed them |
| Save a persistent baseline | Nothing is written to `food_order.validation` |
| Compare automatically | No programmatic PASS/FAIL. You compare the displayed outputs manually |
| Prove full-table equality | Matching selected outputs is evidence for the tested scenario, not proof that every row in every Gold table is identical |

> [!CAUTION]
> Don't describe the current manual notebook workflow as a *full-table automated comparison*.

---

## 8. ✅ Quick run checklist

Use this whenever you repeat the test.

### 🔄 Change-batch verification

- [ ] Prepared change batches are the intended test batch
- [ ] Initial customer snapshot exists before customer changes are applied
- [ ] Source changes are applied in Neon
- [ ] Updated source data is ingested into Databricks
- [ ] Snapshot and Dagster/dbt pipeline completed in the intended order
- [ ] Dagster/dbt run and configured tests completed successfully
- [ ] `gold_change_batch_verification_pyspark` was run
- [ ] Its six outputs were retained as the reference

### 🔁 Idempotency verification

- [ ] Neon source data has not changed since the reference run
- [ ] No additional change batch was applied
- [ ] Dagster/dbt was rerun
- [ ] The rerun completed successfully
- [ ] `gold_idempotency_after` was run
- [ ] All six outputs were compared with Notebook 1
- [ ] No differences were observed in the selected records and attributes

---

## 9. 🧠 Final understanding

```text
Prepared change batches
        ↓
Neon source updates
        ↓
Databricks ingestion
        ↓
dbt snapshots and transformations
        ↓
Dagster / dbt pipeline
        ↓
Gold change-batch verification        ← "Did the changes land correctly?"
        ↓
Rerun Dagster / dbt (same source data)
        ↓
Gold idempotency verification         ← "Did anything change on rerun?"
```

| Notebook | Question it answers |
|----------|---------------------|
| 📓 **Notebook 1** | Did the change batches produce the expected Gold results? |
| 📓 **Notebook 2** | Did those tested Gold results remain unchanged after rerunning the pipeline with the same source data? |

<div align="center">

*Built for FOODORAQ · Neon → Databricks → dbt → Dagster → Gold*

</div>
