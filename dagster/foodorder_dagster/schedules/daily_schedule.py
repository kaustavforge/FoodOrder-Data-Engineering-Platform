"""Daily full-pipeline schedule in India Standard Time."""

from dagster import ScheduleDefinition

from foodorder_dagster.jobs.foodorder_pipeline import foodorder_pipeline_job


# Run the full ingestion and transformation job at 02:00 India time each day.
daily_foodorder_schedule = ScheduleDefinition(
    name="daily_foodorder_schedule",
    job=foodorder_pipeline_job,
    cron_schedule="0 2 * * *",
    execution_timezone="Asia/Kolkata",
    description=(
        "Run the Neon -> Databricks Raw -> dbt FoodOrder pipeline daily at "
        "02:00 Asia/Kolkata. Enable this schedule in Dagster after validation."
    ),
)
