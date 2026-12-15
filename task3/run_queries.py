import re
import sys
import time
from pathlib import Path

from sqlalchemy import create_engine, text

FOLDER = Path(__file__).resolve().parent
DB_PATH = FOLDER / "task3.duckdb"
QUERIES = FOLDER / "queries"


def run_query(conn, filename, params=None):
    sql = (QUERIES / filename).read_text(encoding="utf-8")
    started = time.perf_counter()
    result = conn.execute(text(sql), params or {})
    rows = result.fetchall()
    elapsed = time.perf_counter() - started
    return list(result.keys()), rows, elapsed


def show_query(conn, title, filename, params=None, limit=5):
    columns, rows, elapsed = run_query(conn, filename, params)
    print(f"\n--- {title} ---")
    print(f"rows: {len(rows)}  time: {elapsed:.4f} s")
    print(" | ".join(columns))
    for row in rows[:limit]:
        print(" | ".join(str(value) for value in row))
    return rows


def explain_and_time(conn, filename, params=None):
    sql = (QUERIES / filename).read_text(encoding="utf-8")
    plan_rows = conn.execute(text("EXPLAIN ANALYZE " + sql), params or {}).fetchall()
    plan = "\n".join(str(row[-1]) for row in plan_rows)
    times = []
    for _ in range(3):
        started = time.perf_counter()
        conn.execute(text(sql), params or {}).fetchall()
        times.append(time.perf_counter() - started)
    return sum(times) / 3, times, plan


def show_plan(label, average, plan):
    total = re.search(r"Total Time:\s+([0-9.]+)s", plan)
    if "Index Scan" in plan:
        scan = "Index Scan"
    elif "Table Scan" in plan:
        scan = "Table Scan"
    else:
        scan = "Other"
    print(f"\n{label}")
    print(f"mean time: {average:.4f} s")
    print(f"EXPLAIN total time: {total.group(1) if total else 'n/a'} s")
    print(f"scan type: {scan}")


def main():
    if len(sys.argv) < 2:
        sys.exit("Usage: python task3/run_queries.py <student-id> [scd2|ab|cde|f]")
    mode = sys.argv[2] if len(sys.argv) > 2 else "all"
    engine = create_engine(f"duckdb:///{DB_PATH}")

    if mode == "f":
        with engine.begin() as conn:
            conn.exec_driver_sql("DROP INDEX IF EXISTS idx_fact_branch")
            conn.exec_driver_sql("DROP INDEX IF EXISTS idx_student_id")
            before_c = explain_and_time(conn, "c_branch_growth.sql")
            show_plan("Slowest query c_branch_growth: before index", before_c[0], before_c[2])

            conn.exec_driver_sql(
                (QUERIES / "f_index_branch.sql").read_text(encoding="utf-8")
            )
            after_c = explain_and_time(conn, "c_branch_growth.sql")
            show_plan("Slowest query c_branch_growth: after index", after_c[0], after_c[2])
            conn.exec_driver_sql("DROP INDEX IF EXISTS idx_fact_branch")

            before_lookup = explain_and_time(conn, "f_lookup.sql", {"student_id": 167})
            show_plan("Selective lookup by student_id: before index", before_lookup[0], before_lookup[2])

            conn.exec_driver_sql(
                (QUERIES / "f_index_student.sql").read_text(encoding="utf-8")
            )
            after_lookup = explain_and_time(conn, "f_lookup.sql", {"student_id": 167})
            show_plan("Selective lookup by student_id: after index", after_lookup[0], after_lookup[2])
        return

    with engine.connect() as conn:
        if mode in ("all", "scd2"):
            show_query(conn, "SCD2 most changed students: all versions",
                       "scd2_most_changed.sql", limit=9)
        if mode in ("all", "ab"):
            show_query(conn, "a. Branch monthly events and revenue",
                       "a_branch_monthly.sql", limit=4)
            show_query(conn, "b. Top 3 courses per month",
                       "b_top3_items.sql", limit=4)
        if mode in ("all", "cde"):
            show_query(conn, "c. Branch monthly growth with LAG",
                       "c_branch_growth.sql", limit=4)
            show_query(conn, "d. Never used courses",
                       "d_unused_courses.sql", limit=4)
            show_query(conn, "e. Revenue by branch: SCD2 vs SCD1",
                       "e_scd2_vs_scd1.sql", limit=5)


if __name__ == "__main__":
    main()
