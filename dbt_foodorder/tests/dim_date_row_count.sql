
-- Display the actual and expected date counts.

WITH date_count AS (

    SELECT
        COUNT(*) AS actual_count
    FROM {{ ref('dim_date') }}

),

date_validation AS (

    SELECT
        actual_count,
        1827 AS expected_count
    FROM date_count

)

SELECT
    actual_count,
    expected_count
FROM date_validation
WHERE actual_count != expected_count
