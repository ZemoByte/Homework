WITH monthly AS (
    SELECT b.branch_name,
           d.year,
           d.month,
           COUNT(*) AS event_count,
           SUM(f.revenue) AS revenue
    FROM fact_registration f
    JOIN dim_date d ON f.date_key = d.date_key
    JOIN dim_branch b ON f.event_branch_sk = b.branch_sk
    GROUP BY b.branch_name, d.year, d.month
)
SELECT branch_name,
       year,
       month,
       event_count,
       ROUND(revenue, 2) AS revenue
FROM monthly
ORDER BY branch_name, year, month
