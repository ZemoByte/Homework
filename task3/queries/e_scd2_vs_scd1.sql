WITH scd2 AS (
    SELECT s.branch,
           SUM(f.revenue) AS revenue_scd2
    FROM fact_registration f
    JOIN dim_student s ON f.student_sk = s.student_sk
    GROUP BY s.branch
),
scd1 AS (
    SELECT cur.branch,
           SUM(f.revenue) AS revenue_scd1
    FROM fact_registration f
    JOIN dim_student hist ON f.student_sk = hist.student_sk
    JOIN dim_student cur ON hist.student_id = cur.student_id
                        AND cur.is_current
    GROUP BY cur.branch
)
SELECT COALESCE(scd2.branch, scd1.branch) AS branch,
       ROUND(COALESCE(scd2.revenue_scd2, 0), 2) AS revenue_scd2,
       ROUND(COALESCE(scd1.revenue_scd1, 0), 2) AS revenue_scd1,
       ROUND(COALESCE(scd1.revenue_scd1, 0) - COALESCE(scd2.revenue_scd2, 0), 2) AS difference
FROM scd2
FULL OUTER JOIN scd1 ON scd2.branch = scd1.branch
ORDER BY branch
