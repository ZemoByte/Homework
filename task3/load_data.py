import calendar
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

FOLDER = Path(__file__).resolve().parent
DB_PATH = FOLDER / "task3.duckdb"


def insert_rows(conn, table, columns, rows):
    names = ", ".join(columns)
    binds = ", ".join(":" + name for name in columns)
    sql = f"INSERT INTO {table} ({names}) VALUES ({binds})"
    conn.execute(text(sql), rows)


def main():
    if len(sys.argv) < 2:
        sys.exit("Usage: python task3/load_data.py <student-id>")
    sid = sys.argv[1]

    people_file = next(FOLDER.glob(f"*_people_{sid}.csv"))
    prefix = people_file.name[:-len(f"_people_{sid}.csv")]
    people = pd.read_csv(people_file)
    items = pd.read_csv(FOLDER / f"{prefix}_items_{sid}.csv")
    events = pd.read_csv(FOLDER / f"{prefix}_events_{sid}.csv")
    changes = pd.read_csv(FOLDER / f"{prefix}_changes_{sid}.csv")

    if DB_PATH.exists():
        DB_PATH.unlink()
    engine = create_engine(f"duckdb:///{DB_PATH}")

    with engine.begin() as conn:
        schema = (FOLDER / "schema.sql").read_text(encoding="utf-8")
        for statement in schema.split(";"):
            if statement.strip():
                conn.exec_driver_sql(statement)

        branches = sorted(set(people.branch) | set(events.branch) | set(changes.new_branch))
        branch_map = {name: i for i, name in enumerate(branches, 1)}
        branch_rows = [
            {"branch_sk": branch_map[name], "branch_name": name}
            for name in branches
        ]
        insert_rows(conn, "dim_branch", ["branch_sk", "branch_name"], branch_rows)

        course_rows = []
        course_map = {}
        for i, row in enumerate(items.sort_values("item_id").itertuples(index=False), 1):
            course_map[int(row.item_id)] = i
            course_rows.append({
                "course_sk": i,
                "course_id": int(row.item_id),
                "title": row.title,
                "category": row.category,
                "price": float(row.price),
            })
        insert_rows(
            conn, "dim_course",
            ["course_sk", "course_id", "title", "category", "price"],
            course_rows,
        )

        event_dates = pd.to_datetime(events.event_date).dt.date
        first_date = event_dates.min()
        last_date = event_dates.max()
        date_rows = []
        current = first_date
        while current <= last_date:
            date_rows.append({
                "date_key": int(current.strftime("%Y%m%d")),
                "full_date": current.isoformat(),
                "year": current.year,
                "quarter": (current.month - 1) // 3 + 1,
                "month": current.month,
                "month_name": calendar.month_name[current.month],
                "day": current.day,
                "weekday": current.weekday(),
            })
            current += timedelta(days=1)
        insert_rows(
            conn, "dim_date",
            ["date_key", "full_date", "year", "quarter", "month",
             "month_name", "day", "weekday"],
            date_rows,
        )

        changes["changed_at"] = pd.to_datetime(changes.changed_at).dt.date
        changes_by_person = {
            int(pid): group.sort_values("changed_at")
            for pid, group in changes.groupby("person_id")
        }
        versions = []
        student_sk = 1
        start_date = date(2026, 1, 1)
        applied_changes = 0
        skipped_changes = 0
        for row in people.sort_values("person_id").itertuples(index=False):
            pid = int(row.person_id)
            branch = row.branch
            plan = row.plan
            start = start_date
            person_changes = changes_by_person.get(pid)
            entries = []
            if person_changes is not None:
                for changed_at, group in person_changes.groupby("changed_at", sort=True):
                    last = group.iloc[-1]
                    entries.append((changed_at, last.new_branch, last.new_plan))
            for changed_at, new_branch, new_plan in entries:
                if new_branch == branch and new_plan == plan:
                    skipped_changes += 1
                    continue
                if changed_at <= start:
                    branch, plan = new_branch, new_plan
                    continue
                applied_changes += 1
                valid_to = changed_at - timedelta(days=1)
                versions.append({
                    "student_sk": student_sk,
                    "student_id": pid,
                    "name": row.name,
                    "branch": branch,
                    "plan": plan,
                    "valid_from": start.isoformat(),
                    "valid_to": valid_to.isoformat(),
                    "is_current": False,
                })
                student_sk += 1
                start = changed_at
                branch, plan = new_branch, new_plan
            versions.append({
                "student_sk": student_sk,
                "student_id": pid,
                "name": row.name,
                "branch": branch,
                "plan": plan,
                "valid_from": start.isoformat(),
                "valid_to": None,
                "is_current": True,
            })
            student_sk += 1

        insert_rows(
            conn, "dim_student",
            ["student_sk", "student_id", "name", "branch", "plan",
             "valid_from", "valid_to", "is_current"],
            versions,
        )

        version_frame = pd.DataFrame(versions)
        version_frame["valid_to_key"] = version_frame["valid_to"].fillna("9999-12-31")
        mapped = events.merge(
            version_frame[["student_id", "student_sk", "valid_from", "valid_to_key"]],
            left_on="person_id", right_on="student_id", how="left",
        )
        mapped = mapped[
            (mapped.event_date >= mapped.valid_from)
            & (mapped.event_date <= mapped.valid_to_key)
        ]
        if len(mapped) != len(events):
            raise SystemExit(f"SCD2 mapping failed: {len(mapped)} rows for {len(events)} events")

        price_map = items.set_index("item_id")["price"].to_dict()
        mapped["course_sk"] = mapped.item_id.map(course_map)
        mapped["event_branch_sk"] = mapped.branch.map(branch_map)
        mapped["date_key"] = mapped.event_date.str.replace("-", "", regex=False).astype(int)
        mapped["revenue"] = (mapped.quantity * mapped.item_id.map(price_map)).round(2)
        fact_rows = []
        for row in mapped.itertuples(index=False):
            fact_rows.append({
                "event_id": int(row.event_id),
                "date_key": int(row.date_key),
                "student_sk": int(row.student_sk),
                "course_sk": int(row.course_sk),
                "event_branch_sk": int(row.event_branch_sk),
                "quantity": int(row.quantity),
                "revenue": float(row.revenue),
            })
        insert_rows(
            conn, "fact_registration",
            ["event_id", "date_key", "student_sk", "course_sk",
             "event_branch_sk", "quantity", "revenue"],
            fact_rows,
        )

        counts = {}
        for table in ["dim_date", "dim_branch", "dim_course", "dim_student", "fact_registration"]:
            counts[table] = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()

        current_count = conn.execute(
            text("SELECT COUNT(*) FROM dim_student WHERE is_current")
        ).scalar()
        max_changes = conn.execute(text("""
            SELECT MAX(change_count) FROM (
                SELECT COUNT(*) - 1 AS change_count
                FROM dim_student GROUP BY student_id
            )
        """)).scalar()

    print(f"Domain: {prefix}")
    print(f"Branches: {', '.join(branches)}")
    print(f"dim_date: {counts['dim_date']}")
    print(f"dim_branch: {counts['dim_branch']}")
    print(f"dim_course: {counts['dim_course']}")
    print(f"dim_student: {counts['dim_student']} versions, {current_count} current")
    print(f"fact_registration: {counts['fact_registration']}")
    print(f"SCD2 changes applied: {applied_changes}, skipped no-op: {skipped_changes}")
    print(f"Max changes per student: {max_changes}")


if __name__ == "__main__":
    main()
