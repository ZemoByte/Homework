SELECT student_sk,
       student_id,
       name,
       branch,
       plan,
       valid_from,
       valid_to,
       is_current
FROM dim_student
WHERE student_id = :student_id
ORDER BY valid_from
