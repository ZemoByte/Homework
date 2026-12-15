import sys

import duckdb
import pandas as pd

from common import GOLD, GOLD_DB, get_logger

log = get_logger("load")


def main():
    if len(sys.argv) < 2:
        sys.exit("Usage: python task4/src/load.py <YYYY-MM-DD>")
    date = sys.argv[1]
    path = GOLD / f"gold_{date}.parquet"
    if not path.exists():
        raise SystemExit(f"No gold file for {date}")

    gold = pd.read_parquet(path)
    rows = [
        (
            str(row.sensor),
            str(row.day),
            float(row.avg_temp),
            float(row.max_pm25),
            int(row.hours_pm25_gt35),
        )
        for row in gold.itertuples(index=False)
    ]

    connection = duckdb.connect(str(GOLD_DB))
    connection.execute("""
        CREATE TABLE IF NOT EXISTS gold (
            sensor VARCHAR NOT NULL,
            day DATE NOT NULL,
            avg_temp DOUBLE NOT NULL,
            max_pm25 DOUBLE NOT NULL,
            hours_pm25_gt35 INTEGER NOT NULL CHECK (hours_pm25_gt35 >= 0),
            PRIMARY KEY (sensor, day)
        )
    """)
    before = connection.execute("SELECT COUNT(*) FROM gold").fetchone()[0]
    connection.executemany("""
        INSERT INTO gold (sensor, day, avg_temp, max_pm25, hours_pm25_gt35)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT (sensor, day) DO UPDATE SET
            avg_temp = EXCLUDED.avg_temp,
            max_pm25 = EXCLUDED.max_pm25,
            hours_pm25_gt35 = EXCLUDED.hours_pm25_gt35
    """, rows)
    after = connection.execute("SELECT COUNT(*) FROM gold").fetchone()[0]
    connection.close()

    log.info(
        "load_summary date=%s rows_in=%s rows_before=%s rows_after=%s",
        date, len(rows), before, after,
    )
    print(f"Load {date}: rows_in={len(rows)} rows_before={before} rows_after={after}")


if __name__ == "__main__":
    main()
