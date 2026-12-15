CREATE TABLE dim_date (
    date_key INTEGER PRIMARY KEY,
    full_date DATE NOT NULL UNIQUE,
    year INTEGER NOT NULL,
    quarter INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    month INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    month_name VARCHAR NOT NULL,
    day INTEGER NOT NULL CHECK (day BETWEEN 1 AND 31),
    weekday INTEGER NOT NULL CHECK (weekday BETWEEN 0 AND 6)
);

CREATE TABLE dim_branch (
    branch_sk INTEGER PRIMARY KEY,
    branch_name VARCHAR NOT NULL UNIQUE
);

CREATE TABLE dim_course (
    course_sk INTEGER PRIMARY KEY,
    course_id INTEGER NOT NULL UNIQUE,
    title VARCHAR NOT NULL,
    category VARCHAR NOT NULL CHECK (category IN ('A', 'B', 'C', 'D')),
    price DECIMAL(10, 2) NOT NULL CHECK (price > 0)
);

CREATE TABLE dim_student (
    student_sk BIGINT PRIMARY KEY,
    student_id INTEGER NOT NULL,
    name VARCHAR NOT NULL,
    branch VARCHAR NOT NULL,
    plan VARCHAR NOT NULL CHECK (plan IN ('standart', 'premium')),
    valid_from DATE NOT NULL,
    valid_to DATE,
    is_current BOOLEAN NOT NULL,
    CHECK (valid_to IS NULL OR valid_to >= valid_from)
);

CREATE TABLE fact_registration (
    event_id INTEGER PRIMARY KEY,
    date_key INTEGER NOT NULL REFERENCES dim_date(date_key),
    student_sk BIGINT NOT NULL REFERENCES dim_student(student_sk),
    course_sk INTEGER NOT NULL REFERENCES dim_course(course_sk),
    event_branch_sk INTEGER NOT NULL REFERENCES dim_branch(branch_sk),
    quantity INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 4),
    revenue DECIMAL(12, 2) NOT NULL CHECK (revenue >= 0)
);
