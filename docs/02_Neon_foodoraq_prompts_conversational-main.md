# FOODORAQ Prompts (Conversational Version)

## Prompt 0 — Building the Neon Setup Code

Hey bro, let's get the Neon PostgreSQL setup started for my FOODORAQ project.

Right now all I've got is my `data_project_setup` folder. It has the `ddl` and `datasets` folders inside, and in datasets I already have the baseline seed CSVs and the historical change batches.

First, can you just go through everything and see what I've got? Look at the folder structure, the DDL files, the CSV headers, how the tables connect to each other, and the `pyproject.toml` in the root.

Then I want you to write a clean Python setup for it, using Python 3.12, uv, Psycopg 3 and pandas. Put these files inside `data_project_setup`:

- `config.py` for the paths and environment settings
- `neon.py` for the Neon connection and the database operations we'll reuse everywhere
- `setup_neon.py` to run my existing DDL files in the right order
- `load_data.py` to validate the baseline CSVs and load them into Neon
- `verify_data.py` to check the tables, row counts, primary keys and foreign keys
- `common/schemas.py` to keep all the table schemas and relationships in one place
- `common/validation.py` for the reusable CSV and data checks
- `scripts/generate_data.py`
- `scripts/generate_change_batches.py`
- `scripts/extract_neon.py`
- `scripts/verify_neon.py`

Please make everything real, working code, no placeholders. Use my existing DDL and CSVs as they are. Don't regenerate them, overwrite them or change them. Keep it modular, don't repeat the connection logic in different files, and use safe transactions with proper error handling.

Inspect first, then write the files, and then show me the final folder structure.

One thing, bro: don't create the Neon project, don't run any DDL, don't insert any data and don't apply any change batches yet. Let me review the code first, and we'll do the database setup and loading as separate steps after that.

---

## Prompt 1 — Checking Neon and Loading the Baseline Data

Nice bro, now that we've got the Python files ready, let's load our baseline data into Neon.

First, check that the Neon connection is actually working and the database is ready. If anything is missing, just tell me before you create or change anything.

Once the connection looks good, run the DDL files we already prepared to create the raw schema and its four source tables. Then check the seed CSVs and load them into the right tables, in the correct order so the dependencies work out.

After loading, I want you to verify everything. Show me the row counts for customers, restaurants, food_items and orders, and make sure the primary keys and foreign keys are working properly.

And bro, only load the original seed data for now. Don't touch the historical change batches yet, we'll deal with those later when we get to change-data processing.

If you hit any errors or weird data issues, stop and explain what's going on before moving forward. I just want this first Neon setup and baseline load to be clean and reliable.

---

## Prompt 2 — Same Request, Repeated

Hey bro, same as before. Now that the Python files are done, let's load the baseline data into Neon.

Start by checking that the Neon connection works and the database is ready, and if something's missing, tell me first before you create or change anything. After that, run our prepared DDL files to create the raw schema and the four source tables, validate the seed CSVs, and load them in the correct dependency order.

Then verify it all: show me the row counts for customers, restaurants, food_items and orders, and confirm the primary keys and foreign keys are fine.

Only the original seed data for now, bro. Leave the historical change batches alone until we reach the change-data stage. And if anything breaks or looks off, stop and explain it before going on.

---

## Prompt 3 — Applying the First Change Batch and Testing the Whole Pipeline

Bro, our baseline data is already in Neon, and now I want to see how FOODORAQ handles it when the source data changes.

You remember the historical change-batch CSVs in `data_project_setup/datasets/change_batches/`? Let's use those now. I want to apply the changes to our existing Neon tables first, the way real updates would come into a production database.

Before we start, have a quick look at what we've already built for change-batch processing. If the code's already there, let's reuse it. If something's missing, we can improve it.

Once the changes are in Neon, run our existing Databricks ingestion and trigger the full pipeline through Dagster. I want to watch those changes go all the way through dbt and land in our Gold tables.

I'm really curious about a few things. Is the customer Type 2 history being preserved properly? Do the restaurant and food-item Type 1 updates overwrite the old values the way they should? And do the order changes show up in the fact table?

After the run, compare the results with our original data and see if everything behaves as expected. Then run the pipeline again to make sure it doesn't create duplicates or mess up the customer history.

Let's take it slow, bro. I don't want to rebuild anything because we've already done all that work. I just want to test what we've built and see whether the whole FOODORAQ pipeline really works end to end.

Let's start with the first change batch!

---

## Prompt 4 — Testing All the Change Batches

Bro, I want to test all the historical change batches, not just the customer changes. Can you go through every folder and CSV inside `data_project_setup/datasets/change_batches/` and write separate Python scripts in `data_project_setup/scripts/` to apply each type of change to our Neon tables?

We already did the customer Type 2 processing, so reuse that. For the rest, write the scripts based on what's actually in the CSVs. Just make sure Type 1 updates, Type 2 history, new orders and order status updates are all handled properly.

I want to run each batch on its own, check the changes in Neon, and then test the whole Databricks, dbt and Dagster pipeline. And please don't reload the baseline data or touch the original CSVs.
