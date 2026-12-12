import json
import sys
import time
import tracemalloc
from pathlib import Path

import duckdb

FOLDER = Path(__file__).resolve().parent
RESULTS = FOLDER / "results"


def peak_rss_mb():
    try:
        with open("/proc/self/status") as f:
            for line in f:
                if line.startswith("VmHWM:"):
                    return int(line.split()[1]) / 1024
    except OSError:
        return None
    return None


def main():
    args = sys.argv[1:]
    threads = 1
    if "--threads" in args:
        index = args.index("--threads")
        threads = int(args[index + 1])
        del args[index:index + 2]
    if not args:
        sys.exit("Usage: python task3/agg_duckdb.py <student-id> [--threads N]")

    sid = args[0]
    path = FOLDER / f"sales_{sid}.csv"
    if not path.exists():
        sys.exit(f"File not found: {path}. Run: python gen_w1.py {sid}")

    con = duckdb.connect()
    con.execute(f"SET threads = {threads}")
    source = str(path).replace("'", "''")
    sql = f"""
        SELECT category, store,
               sum(CAST(replace(amount, ',', '.') AS DOUBLE)) AS total,
               count(*) AS n,
               count(*) FILTER (WHERE try_cast(amount AS DOUBLE) IS NULL) AS comma_rows,
               count(*) FILTER (
                   WHERE try_cast(replace(amount, ',', '.') AS DOUBLE) IS NULL
               ) AS bad_rows
        FROM read_csv_auto('{source}', header = true, all_varchar = true)
        GROUP BY category, store
        ORDER BY category, store
    """

    tracemalloc.start()
    started = time.perf_counter()
    rows = con.execute(sql).fetchall()
    elapsed = time.perf_counter() - started
    _, heap_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    aggregates = [
        {"category": row[0], "store": row[1], "total": float(row[2])}
        for row in rows
    ]
    result = {
        "method": "duckdb",
        "student_id": sid,
        "file": path.name,
        "threads": threads,
        "rows": sum(row[3] for row in rows),
        "comma_decimal_rows": sum(row[4] for row in rows),
        "unparseable_rows": sum(row[5] for row in rows),
        "categories": len({row[0] for row in rows}),
        "stores": len({row[1] for row in rows}),
        "combinations": len(rows),
        "aggregates": aggregates,
        "total_amount": sum(item["total"] for item in aggregates),
        "duration_s": round(elapsed, 4),
        "tracemalloc_peak_mb": round(heap_peak / 1000000, 3),
        "peak_rss_mb": round(peak_rss_mb() or 0, 1),
    }

    RESULTS.mkdir(exist_ok=True)
    name = "duckdb.json" if threads == 1 else f"duckdb_{threads}t.json"
    (RESULTS / name).write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(f"Method:                DuckDB SQL ({threads} thread)")
    print(f"Rows:                  {result['rows']:,}")
    print(f"Comma decimals fixed:  {result['comma_decimal_rows']:,}")
    print(f"Unparseable:           {result['unparseable_rows']:,}")
    print(f"Categories x stores:   {result['categories']} x {result['stores']} = {result['combinations']}")
    print(f"Total amount:          {result['total_amount']:,.2f} AZN")
    print(f"Duration:              {elapsed:.2f} s")
    print(f"tracemalloc peak:      {heap_peak / 1000000:.2f} MB")
    print(f"RSS peak:              {result['peak_rss_mb']:.1f} MB")


if __name__ == "__main__":
    main()
