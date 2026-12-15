WITH monthly AS (
    SELECT b.branch_name,
           d.year,
           d.month,
           SUM(f.revenue) AS revenue
    FROM fact_registration f
    JOIN dim_date d ON f.date_key = d.date_key
    JOIN dim_branch b ON f.event_branch_sk = b.branch_sk
    GROUP BY b.branch_name, d.year, d.month
),
growth AS (
    SELECT branch_name,
           year,
           month,
           revenue,
           LAG(revenue) OVER (
               PARTITION BY branch_name
               ORDER BY year, month
           ) AS prev_revenue
    FROM monthly
)
SELECT branch_name,
       year,
       month,
       ROUND(revenue, 2) AS revenue,
       ROUND(prev_revenue, 2) AS prev_revenue,
       ROUND((revenue - prev_revenue) * 100.0 / NULLIF(prev_revenue, 0), 2) AS growth_pct
FROM growth
ORDER BY branch_name, year, month
