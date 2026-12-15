import sys
from pathlib import Path

from sqlalchemy import create_engine, text

FOLDER = Path(__file__).resolve().parent
DB_PATH = FOLDER / "task3.duckdb"


def unsafe_count(conn, branch):
    sql = (
        "SELECT COUNT(*) FROM fact_registration f "
        "JOIN dim_branch b ON f.event_branch_sk = b.branch_sk "
        "WHERE b.branch_name = '" + branch + "'"
    )
    return conn.exec_driver_sql(sql).scalar()


def safe_count(conn, branch):
    sql = text(
        "SELECT COUNT(*) FROM fact_registration f "
        "JOIN dim_branch b ON f.event_branch_sk = b.branch_sk "
        "WHERE b.branch_name = :branch"
    )
    return conn.execute(sql, {"branch": branch}).scalar()


def main():
    engine = create_engine(f"duckdb:///{DB_PATH}")
    normal = "Xətai"
    payload = "Xətai' OR '1'='1"
    with engine.connect() as conn:
        print("Unsafe string concatenation")
        print(f"normal input:  {unsafe_count(conn, normal):,}")
        print(f"injection:     {unsafe_count(conn, payload):,}")
        print()
        print("Parameterized query")
        print(f"normal input:  {safe_count(conn, normal):,}")
        print(f"injection:     {safe_count(conn, payload):,}")


if __name__ == "__main__":
    main()
