SELECT c.course_id,
       c.title,
       c.category,
       c.price
FROM dim_course c
WHERE NOT EXISTS (
    SELECT 1
    FROM fact_registration f
    WHERE f.course_sk = c.course_sk
)
ORDER BY c.course_id
