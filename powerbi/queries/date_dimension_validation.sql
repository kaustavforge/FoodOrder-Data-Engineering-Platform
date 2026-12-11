-- Expected: summary row reports 1,827 dates and the intended date bounds.
SELECT
    COUNT(*) AS actual_date_count,
    MIN(date_day) AS min_date,
    MAX(date_day) AS max_date,
    COUNT(DISTINCT date_key) AS distinct_date_keys,
    COUNT(DISTINCT date_day) AS distinct_date_days
FROM food_order.gold.dim_date;

-- Expected: zero rows (no duplicate keys or days).
SELECT date_key, COUNT(*) AS row_count
FROM food_order.gold.dim_date
GROUP BY date_key
HAVING COUNT(*) <> 1;

SELECT date_day, COUNT(*) AS row_count
FROM food_order.gold.dim_date
GROUP BY date_day
HAVING COUNT(*) <> 1;
