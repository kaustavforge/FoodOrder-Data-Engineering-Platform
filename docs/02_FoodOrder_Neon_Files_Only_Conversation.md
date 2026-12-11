# FoodOrder — Neon files and folder structure

> These headings are only for my reference. I won't paste the headings; I'll use the conversational text under them.

## 1. What I want

Bro, I want to organise the Neon setup for my existing FoodOrder project inside `data_project_setup`. Please check what I already have and keep the existing DDL files and CSV datasets. I want the code to be modular, but I don't want unnecessary folders or extra architecture.

## 2. The files I want

Bro, inside `data_project_setup`, I want `config.py` for shared settings and paths, `neon.py` for reusable Neon connection and database functions, `setup_neon.py` for running my numbered DDL files, `load_data.py` for loading the initial seed CSVs, and `verify_data.py` for checking the database and data.

I also want a `common` folder with `__init__.py`, `schemas.py` and `validation.py`. Keep the dataset definitions and reusable validation logic there.

Inside `data_project_setup/scripts`, I want `__init__.py` and these five working scripts: `generate_data.py`, `generate_change_batches.py`, `apply_customer_changes.py`, `extract_neon.py` and `verify_neon.py`. Please implement them properly, not as empty placeholders. The generator scripts should only run when I ask. The change-batch script should apply the prepared customer changes safely, the extraction script should export the four Neon tables for Databricks, and the verification script should check Neon independently.

I want to keep my existing `ddl` and `datasets` folders as they are. The DDL files should remain in `ddl/`, the original CSVs in `datasets/seed/`, and the prepared change files in `datasets/change_batches/`.

## 3. The structure I have in mind

```text
data_project_setup/
├── ddl/
│   ├── 01_create_raw_schema.sql
│   ├── 02_create_source_tables.sql
│   ├── 03_create_constraints.sql
│   └── 04_create_indexes.sql
├── datasets/
│   ├── seed/
│   │   ├── customers.csv
│   │   ├── restaurants.csv
│   │   ├── food_items.csv
│   │   └── orders.csv
│   └── change_batches/
│       ├── type1_restaurants/
│       ├── type2_customers/
│       ├── type1_food_items/
│       └── orders/
├── common/
│   ├── __init__.py
│   ├── schemas.py
│   └── validation.py
├── scripts/
│   ├── __init__.py
│   ├── generate_data.py
│   ├── generate_change_batches.py
│   ├── apply_customer_changes.py
│   ├── extract_neon.py
│   └── verify_neon.py
├── __init__.py
├── config.py
├── neon.py
├── setup_neon.py
├── load_data.py
├── verify_data.py
└── README.md
```

## 4. A few implementation preferences

Bro, use Python 3.12, `uv` and Psycopg 3, and check my existing `pyproject.toml` before changing dependencies. Read the actual DDL and CSV columns before implementing the schemas and validation. Use `NEON_DATABASE_URL` from `.env`; don't hardcode credentials.

For the initial load, validate all four CSVs first and insert parent tables before child tables. Keep it insert-only so existing records aren't overwritten. Don't apply change batches during the initial load.

For extraction, save each entity under a date folder like `customers/YYYY-MM-DD/customers.csv`. Don't use nested year/month/day folders or `load_date=` folders.

Please keep the rest of my Dagster, Databricks, dbt, Power BI and Docker project unchanged. Don't add DuckDB, Databricks Asset Bundles, another top-level Python package, or a root-level `scripts` folder. Reuse the existing project structure.

## 5. How I want to proceed

Bro, first inspect my existing files and tell me what is already there and what needs to be added or updated. Don't overwrite my datasets or existing code unnecessarily. Show me the proposed changes before making them, and ask before creating the Neon project, running DDL or inserting seed data. That's all I need for this part.
