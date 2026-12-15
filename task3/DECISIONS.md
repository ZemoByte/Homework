# Decisions

## 1. Grain of the fact table: one row per registration event

I used one row per registration event (`event_id`) in `fact_registration`.
Each row links to the date, the student version, the course, and the event
branch, and stores quantity and revenue. I rejected a monthly summary fact or
a one-row-per-student-course fact because those would lose the event date and
branch detail and would make later queries require a redesign. The event grain
gives 25,000 fact rows and supports all queries a to e directly.

## 2. Surrogate keys for dimensions, smart key for date

`dim_student` uses `student_sk`, `dim_course` uses `course_sk`, and
`dim_branch` uses `branch_sk`. `dim_date` uses the integer `date_key` in
`YYYYMMDD` format. I rejected using `student_id` as the primary key of
`dim_student` because SCD type 2 stores several versions for the same student.
The source has 800 students but 838 student versions, and two students have
three versions. The fact table stores `student_sk` for the version active on
the event date and `event_branch_sk` for the branch recorded on the event.

## 3. SCD type 2 on `dim_student`, skipping no-op changes

I applied SCD type 2 to branch and plan with `valid_from`, `valid_to`, and
`is_current`. Of the 45 rows in `changes`, 7 had the same branch and plan as
the current version, so I skipped them. The remaining 38 rows created new
versions. I rejected SCD type 1 because it overwrites history and would make
the SCD2 versus SCD1 difference in query e disappear. I rejected SCD type 3
because it keeps only one previous value, while two students have two real
changes and need three versions.

## 4. Two branch meanings: event branch and student branch

`fact_registration.event_branch_sk` is the branch where the registration
happened, taken from `events.branch`. `dim_student.branch` is the student's
home branch for that version. Queries a and c use the event branch. Query e
compares revenue grouped by the student home branch using SCD2 history and the
current SCD1 value. I rejected using only one branch column because the SCD2
change would not affect event branch revenue and query e would always show a
zero difference. I also rejected dropping the event branch because queries a
and c need the registration branch.

## 5. DENSE_RANK for the top 3 courses per month

Query b uses `DENSE_RANK` partitioned by month and ordered by revenue. I
rejected `RANK` because it leaves gaps when two courses tie, and I rejected
`ROW_NUMBER` because it would choose one of the tied courses arbitrarily. The
current data has 33 result rows, three per month, so there are no ties at the
cutoff, but `DENSE_RANK` keeps the rule correct if ties appear later.
