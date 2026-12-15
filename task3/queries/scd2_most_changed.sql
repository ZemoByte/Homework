WITH change_counts AS (
    SELECT student_id,
           COUNT(*) - 1 AS change_count
    FROM dim_student
    GROUP BY student_id
),
ranked AS (
    SELECT student_id,
           change_count,
           DENSE_RANK() OVER (ORDER BY change_count DESC) AS rnk
    FROM change_counts
)
SELECT s.student_id,
       s.name,
       s.branch,
       s.plan,
       s.valid_from,
       s.valid_to,
       s.is_current,
       r.change_count
FROM dim_student s
JOIN ranked r ON s.student_id = r.student_id
WHERE r.rnk = 1
ORDER BY s.student_id, s.valid_from
