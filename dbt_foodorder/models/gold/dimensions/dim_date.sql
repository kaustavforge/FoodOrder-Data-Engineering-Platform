{{ config(materialized='table', file_format='delta') }}

WITH dates AS (
    SELECT EXPLODE(SEQUENCE(DATE('2024-01-01'), DATE('2028-12-31'), INTERVAL 1 DAY)) AS date_day
)
SELECT
    CAST(DATE_FORMAT(date_day, 'yyyyMMdd') AS INT) AS date_key,
    date_day,
    DAY(date_day) AS day_of_month,
    MONTH(date_day) AS month_number,
    DATE_FORMAT(date_day, 'MMMM') AS month_name,
    QUARTER(date_day) AS quarter_number,
    YEAR(date_day) AS year_number,
    DAYOFWEEK(date_day) AS day_of_week,
    CASE WHEN DAYOFWEEK(date_day) IN (1, 7) THEN TRUE ELSE FALSE END AS is_weekend
FROM dates
