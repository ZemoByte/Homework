SELECT d.year,
       d.month,
       c.course_id,
       c.title,
       c.category,
       ROUND(SUM(f.revenue), 2) AS revenue,
       DENSE_RANK() OVER (
           PARTITION BY d.year, d.month
           ORDER BY SUM(f.revenue) DESC
       ) AS item_rank
FROM fact_registration f
JOIN dim_date d ON f.date_key = d.date_key
JOIN dim_course c ON f.course_sk = c.course_sk
GROUP BY d.year, d.month, c.course_id, c.title, c.category
QUALIFY DENSE_RANK() OVER (
    PARTITION BY d.year, d.month
    ORDER BY SUM(f.revenue) DESC
) <= 3
ORDER BY d.year, d.month, item_rank, c.course_id
