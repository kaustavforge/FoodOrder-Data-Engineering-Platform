# FoodOrder — Modular Neon Setup and Python Implementation

## 1. Your role

Act as a Senior Data Engineer, Python Engineer and PostgreSQL Engineer.

Your responsibility is to implement the Neon PostgreSQL source database setup for my existing FoodOrder Data Engineering Platform.

Work as an agentic coding assistant inside VS Code.

Use:
- Neon MCP for Neon project/database inspection and operations.
- Existing SQL DDL files for database structure.
- Python 3.12 and uv.
- Psycopg 3 for PostgreSQL connectivity.
- Modular Python architecture for maintainable code.

I want a complete Modular implementation, not a single-file implementation.

I already have the DDL files and CSV datasets. Inspect and reuse them. Do not regenerate or overwrite the supplied datasets.

---

## 2. Inspect my existing repository first

Inspect the actual repository before making changes.

Pay particular attention to:

- `data_project_setup/ddl/`
- `data_project_setup/datasets/seed/`
- `data_project_setup/datasets/change_batches/`
- `data_project_setup/README.md`
- `docs/07_NEON_SETUP.md`
- `docs/08_NEON_MCP_VSCODE.md`
- Root `pyproject.toml`
- `.env.example`
- `.gitignore`
- Existing Python modules, if present.

Inspect:
1. SQL DDL definitions.
2. Table columns and PostgreSQL data types.
3. Primary keys and foreign keys.
4. UNIQUE, NOT NULL and CHECK constraints.
5. Index definitions.
6. CSV headers and row counts.
7. Relationships between the source datasets.
8. Existing Python implementation and dependencies.

Do not assume that a file or directory is missing without inspecting it.

If a module already exists, inspect and improve it rather than blindly replacing it.

Preserve existing project functionality and business logic.

---

## 3. Required Modular project structure

Create or maintain this structure:

```text
data_project_setup/
├── ddl/                              # Existing SQL DDL
│   ├── 01_create_raw_schema.sql
│   ├── 02_create_source_tables.sql
│   ├── 03_create_constraints.sql
│   └── 04_create_indexes.sql
│
├── datasets/                         # Existing datasets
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
│
├── common/
│   ├── __init__.py
│   ├── schemas.py
│   └── validation.py
│
├── scripts/
│   ├── __init__.py
│   ├── generate_data.py
│   ├── generate_change_batches.py
│   ├── apply_customer_changes.py
│   ├── extract_neon.py
│   └── verify_neon.py
│
├── __init__.py
├── config.py
├── neon.py
├── setup_neon.py
├── load_data.py
├── verify_data.py
└── README.md
```

### Mandatory file-generation rules

All the following files are required implementation deliverables:

- `config.py`
- `neon.py`
- `setup_neon.py`
- `load_data.py`
- `verify_data.py`
- `common/schemas.py`
- `common/validation.py`
- `scripts/generate_data.py`
- `scripts/generate_change_batches.py`
- `scripts/apply_customer_changes.py`
- `scripts/extract_neon.py`
- `scripts/verify_neon.py`

Do not mark the five scripts as optional or leave them as placeholders.

Every script must contain working implementation logic and a proper executable entry point.

However, generating these files does not mean executing every workflow automatically. Data generation and change-batch application require my explicit request.

### Architecture restrictions

- Do not create a top-level `foodorder/` Python package.
- Do not create `data_project_setup/core/`.
- Do not create `data_project_setup/bronze/`.
- Do not create a custom `cli.py`.
- Do not create `transformations.py` or `logging_utils.py`.
- Keep `common/` for shared schema and validation logic.
- Keep all Neon-specific utilities inside `data_project_setup/scripts/`.
- Keep Databricks scripts under `databricks/scripts/`.
- Keep dbt helper scripts under `dbt_foodorder/scripts/`.
- Do not create a shared root `scripts/` directory.
- Do not introduce duplicate database connection or validation logic.

Preserve the existing Dagster, Databricks, dbt, Power BI, tests, documentation and Docker functionality.

---

## 4. Neon project creation and database setup

This FoodOrder setup requires a NEW, separate Neon project.

Do not reuse an existing project's database for this setup.

First inspect the available Neon MCP tools and their actual capabilities.

Then follow this process:

1. Inspect accessible Neon projects and branches for context.
2. Ask me for the new FoodOrder Neon project name.
3. Retrieve the actual supported Neon regions through the available MCP capabilities.
4. Show me the available regions.
5. Ask me to select the region.
6. Wait for my response and approval.
7. Create the new Neon project.
8. Verify its default branch.
9. Create a separate PostgreSQL database named `food_order_db`.
10. Verify the database exists.

Never:
- Reuse an existing project for this setup.
- Silently use `neondb` instead of `food_order_db`.
- Invent region names.
- Invent project IDs.
- Create cloud resources without approval.

If Neon MCP cannot perform a particular operation, explain exactly which operation is unsupported and tell me how to perform that specific operation in Neon Console.

Do not expose database credentials.

Use the root `.env` file:

`NEON_DATABASE_URL=...`

Keep `.env.example` placeholders only and ensure `.env` is ignored by Git.

---

## 5. Raw schema and source-table creation using existing DDL

Treat the existing numbered DDL files as the source of truth.

Execute them against the new `food_order_db` database using Neon MCP where supported.

### DDL execution order

1. `01_create_raw_schema.sql`
2. `02_create_source_tables.sql`
3. `03_create_constraints.sql`
4. `04_create_indexes.sql`

### Expected database structure

```text
food_order_db
└── raw
    ├── customers
    ├── restaurants
    ├── food_items
    └── orders
```

### DDL requirements

**01 — Schema creation**

Create the `raw` schema using safe, non-destructive SQL.

**02 — Source tables**

Create all four tables explicitly under `raw`.

**03 — Constraints**

Create the primary keys, foreign keys and other supplied constraints.

**04 — Indexes**

Create the indexes specified by the existing DDL.

All source tables and foreign-key references must be schema-qualified.

No FoodOrder source tables should be created in `public`.

Do not drop, truncate, delete, rename or migrate existing objects.

If similarly named tables exist in another schema, report them and ask me before any migration or destructive operation.

Before executing DDL:
- Inspect the files.
- Compare the target database with the supplied DDL.
- Show the execution plan.
- Obtain my approval.

After execution, verify the actual schema, tables, constraints and indexes.

`setup_neon.py` must also provide a local Python fallback for executing the numbered DDL files.

---

## 6. Primary keys, foreign keys and referential integrity

Use the actual DDL as the source of truth.

Expected relationships:

| Table | Primary key | Foreign keys |
|---|---|---|
| customers | customer_id | None |
| restaurants | restaurant_id | None |
| food_items | food_item_id | restaurant_id → raw.restaurants.restaurant_id |
| orders | order_id | customer_id → raw.customers.customer_id; restaurant_id → raw.restaurants.restaurant_id; food_item_id → raw.food_items.food_item_id |

Verify these relationships against the actual DDL.

### Required implementation

In `common/schemas.py`, centralize:

- Table names.
- Canonical source columns.
- Primary keys.
- Foreign-key relationships.
- Supported source tables.
- Foreign-key-safe loading order.

In `common/validation.py`, implement reusable validation for:

- Duplicate primary keys.
- Null and blank primary keys.
- Missing foreign-key references.
- Orphan records.
- Missing required values.
- Unexpected or missing columns.
- Data-type validation.
- DDL constraints.
- Relevant business rules.

Requirements:

1. Preserve all supplied natural key values.
2. Never infer foreign keys only from column names.
3. Load parent tables before child tables.
4. Validate source foreign-key references before insertion.
5. Validate actual database relationships after loading.
6. Never silently discard invalid records.
7. Never drop or modify constraints without approval.

---

## 7. Modular Python implementation responsibilities

### A. `config.py`

Implement:

- Repository root resolution using `pathlib`.
- DDL directory configuration.
- Seed dataset directory configuration.
- Change-batch directory configuration.
- Environment variable loading.
- `NEON_DATABASE_URL` access.
- Centralized project paths.

Do not duplicate paths throughout the project.

### B. `common/schemas.py`

Implement centralized metadata for:

- Customers.
- Restaurants.
- Food items.
- Orders.

Include canonical source columns, primary keys and verified foreign-key relationships.

### C. `common/validation.py`

Implement reusable validation for all supplied datasets.

Validate:

- Required files.
- Required columns.
- Missing and unexpected columns.
- Blank required fields.
- Duplicate primary keys.
- Data types.
- Dates and timestamps.
- Numeric and Boolean values.
- Foreign-key references.
- NOT NULL constraints.
- UNIQUE constraints.
- CHECK constraints.
- Business-specific validation rules.

Use the actual DDL as the source of truth.

Report filename, row number, column name and reason for every validation issue.

Do not silently discard invalid records.

### D. `neon.py`

Implement reusable Neon database operations using Psycopg 3:

- Database connection management.
- Safe connection and cursor handling.
- Initial seed insertion.
- Separate change-batch upsert operations.
- Raw-table extraction.
- Parameterized SQL.
- Safe identifier composition with `psycopg.sql` where identifiers are dynamic.
- Transaction management.
- Meaningful exception handling.

Keep database operations centralized here.

Do not duplicate connection logic across scripts.

### E. `setup_neon.py`

Implement:

- Discovery of numbered DDL files.
- Numeric sorting.
- Ordered DDL execution.
- Database setup through Psycopg 3.
- Existing schema checks.
- Execution reporting.
- Safe failure handling.

This is the local Python fallback for DDL execution. Neon MCP remains the recommended interactive setup route.

Never drop or truncate database objects.

### F. `load_data.py`

Implement the initial seed-loading workflow.

Responsibilities:

1. Load the seed CSV files.
2. Validate all four datasets.
3. Check primary-key uniqueness.
4. Check foreign-key relationships.
5. Load parent tables before child tables.
6. Insert records safely.
7. Use insert-only behaviour.
8. Use `ON CONFLICT DO NOTHING` or equivalent.
9. Use transaction handling.
10. Report inserted and already-existing records.

Do not overwrite existing records during initial seed loading.

Do not apply change batches during this operation.

### G. `verify_data.py`

Implement database verification for:

- Database connection.
- Database name.
- `raw` schema.
- Four source tables.
- Primary keys.
- Foreign keys.
- Indexes.
- Row counts.
- Duplicate and null primary keys.
- Orphan references.
- Business constraints.
- Source-to-database record reconciliation.

Provide a meaningful verification report.

---

## 8. Mandatory scripts implementation

All five scripts must be generated with complete working functionality.

They are mandatory deliverables, not optional files.

### 8.1 `scripts/generate_data.py`

Purpose: Generate synthetic baseline datasets when explicitly requested.

Implement:

- Faker-based data generation.
- Customer generation.
- Restaurant generation.
- Food-item generation.
- Order generation.
- Configurable row counts through command-line arguments.
- Primary-key and foreign-key consistency.
- Realistic dates, prices, ratings and order statuses.
- CSV output to the existing `datasets/seed/` directory.

Requirements:

- Follow the actual schema definitions.
- Preserve business constraints.
- Generate parent records before dependent records.
- Never overwrite existing supplied CSVs without approval.
- Provide a proper executable entry point.
- Do not run automatically during setup.

### 8.2 `scripts/generate_change_batches.py`

Purpose: Generate synthetic incremental change-batch datasets.

Implement:

- Type 1 restaurant changes.
- Type 2 customer changes.
- Type 1 food-item changes.
- Order status updates.
- Orders after customer changes.

Requirements:

- Follow the existing change-batch directory structure.
- Preserve primary and foreign key relationships.
- Generate realistic before/after changes.
- Preserve timestamps and business rules.
- Support configurable batch sizes.
- Never overwrite supplied change-batch files without approval.
- Provide a proper executable entry point.
- Do not execute automatically.

### 8.3 `scripts/apply_customer_changes.py`

Purpose: Apply approved incremental change batches to Neon.

Implement:

- Read prepared customer change batches.
- Validate incoming records.
- Reuse `neon.py` connection and upsert functions.
- Apply Type 2 customer changes using the supplied current-state source-table model.
- Apply relevant customer updates without losing historical values needed for downstream SCD Type 2 processing.
- Use safe transaction handling.
- Prevent older `updated_at` records from overwriting newer records where supported by the actual data model.
- Report inserted, updated, unchanged and rejected records.

Do not execute automatically after initial seed loading.

Do not apply changes before the baseline dbt snapshot has been created.

### 8.4 `scripts/extract_neon.py`

Purpose: Extract the four source tables from Neon for Databricks ingestion.

Implement:

- Extract `raw.customers`.
- Extract `raw.restaurants`.
- Extract `raw.food_items`.
- Extract `raw.orders`.
- Reuse connection and extraction logic from `neon.py`.
- Support batch IDs where appropriate.
- Support incremental extraction where supported by the source model.
- Write CSV files using the existing project conventions.
- Report extracted record counts.

Use date-wise landing directories:

`entity/YYYY-MM-DD/`

Example:

```text
customers/2026-11-21/customers.csv
restaurants/2026-11-21/restaurants.csv
food_items/2026-11-21/food_items.csv
orders/2026-11-21/orders.csv
```

Do not introduce nested `YYYY/MM/DD/` directories.

Do not upload files to Databricks through Neon MCP. Databricks Volume upload remains part of the existing Databricks workflow.

### 8.5 `scripts/verify_neon.py`

Purpose: Provide a standalone Neon verification entry point.

Implement:

- Connection verification.
- Database-name verification.
- Raw-schema verification.
- Four-table verification.
- Primary-key verification.
- Foreign-key verification.
- Row-count verification.
- Orphan-record checks.
- Relevant business-rule checks.

Reuse functions from `verify_data.py`.

Print a clear pass/fail verification report.

Provide a proper executable entry point.

---

## 9. Seed data loading workflow

Inspect the existing files:

- `customers.csv`
- `restaurants.csv`
- `food_items.csv`
- `orders.csv`

Validate all datasets before insertion.

Check:

- Required columns.
- Duplicate keys.
- Null values.
- Data types.
- Foreign-key references.
- DDL constraints.
- Business rules.

Examples of business rules to verify against the actual DDL:

- Restaurant ratings between 0 and 5.
- Nonnegative food-item prices.
- Positive order quantities.
- Nonnegative order prices, discounts, tax and delivery fees.
- Discounts not exceeding the gross item amount.
- Customer ratings between 1 and 5 when supplied.
- Allowed order statuses.

If validation errors exist, report them and stop before insertion.

Use the loading order:

1. customers
2. restaurants
3. food_items
4. orders

Use Psycopg 3 and parameterized SQL or COPY where appropriate.

Use transaction management.

Use insert-only initial loading.

Never silently overwrite existing records.

Display:

| Table | CSV rows | Inserted | Already existed | Rejected |
|---|---:|---:|---:|---:|
| customers | | | | |
| restaurants | | | | |
| food_items | | | | |
| orders | | | | |

---

## 10. Change-batch and SCD workflow

Keep initial loading separate from incremental processing.

The intended sequence is:

1. Generate or reuse baseline seed datasets.
2. Create Neon source database.
3. Load initial seed data.
4. Extract baseline Neon tables.
5. Run initial Databricks Bronze ingestion.
6. Run the initial dbt snapshot.
7. Generate or reuse approved change batches.
8. Apply customer and other source changes to Neon.
9. Extract updated source tables.
10. Run subsequent Databricks Bronze MERGE processing.
11. Run dbt snapshots again.
12. Verify Type 1 and Type 2 behaviour.

Do not execute change-batch scripts automatically.

Do not generate new change batches when supplied batches already exist unless I explicitly ask.

Preserve the historical values and effective-date logic required for downstream SCD Type 2 processing.

---

## 11. Extraction and downstream compatibility

The Neon extraction must remain compatible with the existing Databricks ingestion project.

Requirements:

- Use the existing source-table names.
- Preserve column names and data types.
- Preserve primary and foreign key values.
- Maintain date-wise landing folders.
- Support the existing batch-ID convention where present.
- Avoid changing the Databricks ingestion interface.
- Do not introduce unnecessary staging formats.

Neon remains the operational source database.

Databricks remains the analytical platform.

dbt remains responsible for downstream transformations and snapshots.

Dagster remains responsible for orchestration.

Do not introduce a direct Neon resource into Dagster.

---

## 12. Dependencies and environment

Inspect the existing `pyproject.toml`.

Reuse the existing Python 3.12 environment and uv dependency management.

Use:

- pandas
- Faker
- `psycopg[binary]`
- python-dotenv

Use Psycopg 3, not psycopg2.

Do not use DuckDB.

Do not create another virtual environment.

Do not unnecessarily change existing Dagster, dbt or Databricks dependency versions.

Do not introduce duplicate dependency files.

Use `.env` with:

`NEON_DATABASE_URL=...`

Update `.env.example` with placeholders only.

Ensure `.env` is ignored by Git.

Never expose credentials.

---

## 13. Preserve the rest of the FoodOrder platform

Do not unnecessarily modify:

- Dagster assets.
- Dagster jobs.
- Dagster schedules and sensors.
- Databricks notebooks.
- Databricks ingestion scripts.
- dbt models.
- dbt snapshots.
- dbt macros.
- Power BI files.
- Docker configuration.
- Existing tests.
- Existing business logic.

Do not introduce Databricks Asset Bundles.

Do not restructure unrelated project folders.

If a downstream interface genuinely needs modification, explain why and obtain my approval first.

---

## 14. Mandatory approval workflow

Follow the stages in order.

### Stage 1 — Repository inspection

Inspect the repository, existing code, DDL, CSV datasets, dependencies and Neon MCP capabilities.

Show:

- Existing files.
- Missing files.
- Files to update.
- Table and relationship definitions.
- CSV row counts.
- Existing validation issues.
- Proposed implementation plan.

Do not create cloud resources or modify files yet.

### Stage 2 — Neon project creation

Ask me for the new project name.

Show the actual supported regions through Neon MCP.

Ask me to select a region.

Wait for approval before creating the project.

### Stage 3 — Database creation

Create or verify `food_order_db` in the new project's default branch.

Ask for approval before creating the database.

### Stage 4 — Raw schema and DDL execution

Show the numbered DDL execution plan.

Ask for approval.

Execute DDL 01, 02, 03 and 04 through Neon MCP where supported.

Verify the resulting schema, tables, constraints and indexes.

### Stage 5 — Modular Python generation

Generate or update all required Python modules.

Generate all five mandatory scripts:

- `generate_data.py`
- `generate_change_batches.py`
- `apply_customer_changes.py`
- `extract_neon.py`
- `verify_neon.py`

Do not leave placeholder files or TODO-only implementations.

Do not generate duplicate modules.

### Stage 6 — Validation

Run validation against the supplied seed datasets.

Show the validation report.

Stop if blocking errors exist.

### Stage 7 — Initial seed loading

Ask for approval before inserting records.

Execute the seed loader.

Do not execute change-batch application.

### Stage 8 — Verification

Run database verification using Python and Neon MCP where supported.

Verify actual database row counts, PKs, FKs and business constraints.

### Stage 9 — Final report

Report:

1. Neon project and branch.
2. Database name.
3. Schema and source tables.
4. DDL execution results.
5. All generated or updated Python modules.
6. All five generated scripts.
7. Seed dataset counts.
8. Inserted and already-existing record counts.
9. Rejected records.
10. PK/FK verification.
11. Database integrity results.
12. Commands for running each workflow.
13. Remaining manual actions.

Never claim success without actual tool or command confirmation.

---

## 15. Expected execution commands

Use the existing uv environment.

DDL fallback:

```powershell
uv run python -m data_project_setup.setup_neon
```

Initial seed loading:

```powershell
uv run python -m data_project_setup.load_data
```

Verification:

```powershell
uv run python -m data_project_setup.verify_data
```

Generate baseline data when explicitly requested:

```powershell
uv run python -m data_project_setup.scripts.generate_data --orders 1000
```

Generate change batches when explicitly requested:

```powershell
uv run python -m data_project_setup.scripts.generate_change_batches
```

Apply customer changes when explicitly requested:

```powershell
uv run python -m data_project_setup.scripts.apply_customer_changes
```

Extract Neon source tables:

```powershell
uv run python -m data_project_setup.scripts.extract_neon --batch-id my_batch
```

Verify Neon:

```powershell
uv run python -m data_project_setup.scripts.verify_neon
```

Ensure each command matches the actual implemented argument interface.

---

## 16. Start now

Begin with Stage 1 only.

Inspect the actual repository, DDL files, seed CSVs, change batches, existing Python modules, project dependencies and Neon MCP capabilities.

Show me your inspection report and proposed implementation plan.

Do not create a Neon project, database, schema or tables, execute DDL, modify files, generate datasets or insert records until I approve the corresponding stage.