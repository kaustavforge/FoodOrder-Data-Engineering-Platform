-- Expected: zero rows. Each customer should have exactly one current version.
SELECT
    customer_id,
    SUM(CASE WHEN is_current THEN 1 ELSE 0 END) AS current_versions
FROM food_order.gold.dim_customers
GROUP BY customer_id
HAVING SUM(CASE WHEN is_current THEN 1 ELSE 0 END) <> 1;

-- Expected: zero rows. Detect overlapping effective intervals for the same customer.
SELECT
    a.customer_id,
    a.customer_key AS customer_version_a,
    b.customer_key AS customer_version_b,
    a.effective_from AS a_effective_from,
    a.effective_to AS a_effective_to,
    b.effective_from AS b_effective_from,
    b.effective_to AS b_effective_to
FROM food_order.gold.dim_customers a
JOIN food_order.gold.dim_customers b
    ON a.customer_id = b.customer_id
   AND a.customer_key < b.customer_key
   AND a.effective_from < b.effective_to
   AND b.effective_from < a.effective_to;
