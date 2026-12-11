<div align="center">
  <h1>FOODORAQ - End-to-End Data Platform</h1>
  <img src="assets/foodorder-banner.svg" alt="Animated FOODORAQ data platform banner" width="100%">
  <br>
  <p>
    <strong>An end-to-end food-order analytics platform — from operational PostgreSQL data to trusted, business-ready insights.</strong>
  </p>
  <p>
    <a href="https://github.com/kaustavforge">GitHub · @kaustavforge</a>
    &nbsp;·&nbsp;
    <a href="https://www.linkedin.com/in/kaustavroychowdhury/">LinkedIn · Kaustav Roy Chowdhury</a>
  </p>
</div>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white" alt="Python">
  <a href="https://dagster.io"><img src="assets/dagster-icon.png" alt="Dagster logo" width="28" height="28"></a>
  <img src="https://img.shields.io/badge/Dagster-7950DD" alt="Dagster">
  <img src="https://img.shields.io/badge/Transform-dbt-FF694B?logo=dbt&logoColor=white" alt="dbt">
  <img src="https://img.shields.io/badge/Lakehouse-Databricks-FF3621?logo=databricks&logoColor=white" alt="Databricks">
  <img src="https://img.shields.io/badge/Source-Neon-00E599?logo=neon&logoColor=111111" alt="Neon">
  <img src="https://img.shields.io/badge/BI-Power%20BI-F2C811?logo=powerbi&logoColor=111111" alt="Power BI">
</p>

## ✨ Project at a glance

FOODORAQ is a portfolio data-engineering project that turns food-ordering source data into analytics-ready models and Power BI reporting. It combines Neon PostgreSQL, Databricks Lakeflow Connect, dbt, and Dagster in a layered workflow, with Python utilities for source setup, validation, and data management.

**The goal:** demonstrate a maintainable pipeline with explicit orchestration, visible data lineage, tested transformations, and a dimensional analytics layer.

## 🏗️ Architecture

The project architecture illustration and the Dagster asset graph below show the platform overview and the implemented pipeline lineage.

<p align="center">
  <img src="assets/My_Project_Architecture.png" alt="FOODORAQ data platform architecture" width="100%">
</p>

### Dagster asset graph

This is the actual Dagster lineage from the project. Its original SVG uses embedded HTML, which GitHub may render as empty node boxes, so the graph is shown here as a browser-rendered image. [Open the original Dagster SVG](assets/Dagster.svg).

<p align="center">
  <img src="assets/Dagster_Lineage.png" alt="Rendered Dagster asset lineage graph for FOODORAQ" width="100%">
</p>

Dagster records ingestion as `neon_lakeflow_ingestion`, marks successful arrival with `raw_landing_batch`, and exposes the four Raw source tables for lineage. `dagster-dbt` represents dbt models as assets. The daily schedule is configured for **02:00 Asia/Kolkata** and should be enabled after a successful manual run.

## 🧰 Technology stack

| Area | Technologies |
|---|---|
| Source database | Neon PostgreSQL |
| Ingestion and lakehouse | Databricks Lakeflow Connect, Unity Catalog |
| Transformations and tests | dbt Core, `dbt-databricks`, SQL |
| Orchestration and lineage | Dagster, `dagster-dbt`, Databricks SDK |
| Data setup utilities | Python, Psycopg 3, Pandas, Pydantic |
| Analytics and reporting | Gold dimensional models, Power BI |
| Python environment | Python 3.12+, `uv` |

## 🔄 Data layers

1. **Source:** customers, restaurants, food items, and orders in Neon PostgreSQL.
2. **Raw:** Lakeflow Connect ingests source tables into the `food_order.raw` Unity Catalog schema.
3. **Bronze:** source-aligned dbt models.
4. **Quarantine:** models for records that need to be isolated for data-quality reasons.
5. **Silver:** cleaned and standardized staging models.
6. **Snapshot:** customer history tracked with a dbt SCD Type 2 snapshot.
7. **Gold:** dimensions, the order fact, an order-level OBT, and aggregate marts for reporting.

Gold includes `dim_customers`, `dim_restaurants`, `dim_food_items`, `dim_date`, `fact_orders`, `obt_order_analytics`, and aggregate models. `fact_orders` is designed at one row per order; the customer dimension preserves history through the snapshot workflow.

## 📁 Repository map

```text
Food_Order_Project/
├── assets/
├── data_project_setup/
├── databricks/
├── dagster/
├── dbt_foodorder/
├── docs/
├── powerbi/
├── tests/
├── .env.example
├── pyproject.toml
└── uv.lock
```

**What each part contains**

- `assets/` — Architecture illustration and Dagster lineage visuals.
- `data_project_setup/` — Neon DDL, seed data, validation, and Python utilities.
- `databricks/` — Catalog setup and Neon ingestion notebooks.
- `dagster/` — Dagster code location, assets, jobs, and schedule.
- `dbt_foodorder/` — Bronze, Quarantine, Silver, snapshots, and Gold models.
- `docs/` — Connection, dbt, and Dagster implementation guides.
- `powerbi/` — Power BI report and supporting DAX/model files.
- `tests/` — Project tests.
- `.env.example` — Environment-variable template.
- `pyproject.toml` and `uv.lock` — Python dependencies and locked versions.

## 🚀 Getting started

### Prerequisites

- Python **3.12 or newer** (the project supports Python `<3.14`)
- [`uv`](https://docs.astral.sh/uv/)
- Access to the Neon database and Databricks workspace used by your setup

### Install and configure

```powershell
uv sync
Copy-Item .env.example .env
```

Edit `.env` with your own connection details and Databricks credentials. At minimum, configure `NEON_DATABASE_URL`, `DATABRICKS_HOST`, `DATABRICKS_TOKEN`, and `DATABRICKS_INGESTION_JOB_ID`. Never commit `.env` or real credentials.

Dagster also needs a valid dbt `profiles.yml`. By default it looks in `%USERPROFILE%\.dbt` on Windows; set `DBT_PROFILES_DIR` in `.env` if your profile is stored elsewhere. The Databricks workspace must already have the Lakeflow Connect pipeline and a Job configured to run it. Dagster triggers and monitors that existing Job; it does not create the Databricks resources or connect directly to Neon for ingestion.

### Prepare and validate the Neon source

The commands below apply the repository's numbered DDL, validate the supplied seed CSV files, load the seed data, and verify the resulting source database:

```powershell
uv run python -m data_project_setup.setup_neon
uv run python -m data_project_setup.load_data --validate-only
uv run python -m data_project_setup.load_data
uv run python -m data_project_setup.verify_data
```

To run the independent Neon verification utility:

```powershell
uv run python -m data_project_setup.scripts.verify_neon
```

### Start Dagster

```powershell
uv run dagster dev -w dagster/workspace.yaml
```

Open the local URL printed by Dagster. Run the full pipeline manually and confirm ingestion and dbt materializations succeed before enabling `daily_foodorder_schedule`. A separate dbt reprocess job is available for transformations over data already present in Raw.

## 🔐 Configuration notes

- Keep secrets in your local `.env`; `.env.example` contains placeholders only.
- Databricks credentials and the ingestion Job ID are environment configuration, not source-code constants.
- Lakeflow Connect performs the Neon-to-Databricks ingestion. Optional CDC setup material is under `databricks/01_cdc_setup-(optional)/`.
- The customer snapshot captures states visible when it runs; it cannot recreate intermediate updates that were never retained by the source ingestion.
- The architecture image is an overview. Refer to the current Dagster lineage and guides below for implementation details.

## 📚 Project guides

- [Neon and Databricks PostgreSQL connection guide](docs/01_neon-databricks-postgres-connection.md)
- [Neon source setup and data utility guide](data_project_setup/README.md)
- [dbt end-to-end implementation guide](docs/03_FoodOrder_dbt_Instruction_Readme.md)
- [Dagster build and run guide](docs/04_FoodOrder_Dagster_From_Scratch_Guide.md)
- [Dagster code location notes](dagster/README.md)
- [Power BI report pages](powerbi/reports/report_pages.md)

## 👋 About

Built by **Kaustav Roy Chowdhury**.

- GitHub: [@kaustavforge](https://github.com/kaustavforge)
- LinkedIn: [Kaustav Roy Chowdhury](https://www.linkedin.com/in/kaustavroychowdhury/)

## 💬 Developer quote

> “Good data engineering turns raw events into trusted decisions.”
>
> — FOODORAQ project motto
