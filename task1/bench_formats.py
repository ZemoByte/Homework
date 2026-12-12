import json
import sys
import time
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

FOLDER = Path(__file__).resolve().parent
RESULTS = FOLDER / "results"
REPS = 3


def avg_time(func):
    func()
    runs = []
    for _ in range(REPS):
        started = time.perf_counter()
        func()
        runs.append(round(time.perf_counter() - started, 4))
    return sum(runs) / REPS, runs


def parquet_meta(path):
    meta = pq.ParquetFile(path).metadata
    compressions = sorted({
        meta.row_group(0).column(i).compression.upper()
        for i in range(meta.num_columns)
    })
    return {
        "rows": meta.num_rows,
        "columns": meta.num_columns,
        "row_groups": meta.num_row_groups,
        "compressions": compressions,
        "created_by": meta.created_by,
    }


def main():
    if len(sys.argv) < 2:
        sys.exit("Usage: python task2/bench_formats.py <student-id>")
    sid = sys.argv[1]
    csv_path = FOLDER / f"sales_{sid}.csv"
    jsonl_path = FOLDER / f"sales_{sid}.jsonl"
    snappy_path = FOLDER / f"sales_{sid}_snappy.parquet"
    zstd_path = FOLDER / f"sales_{sid}_zstd.parquet"
    if not csv_path.exists():
        sys.exit(f"File not found: {csv_path}. Run: python gen_w1.py {sid}")

    df = pd.read_csv(csv_path, dtype={"amount": str})
    df["amount"] = pd.to_numeric(df["amount"].str.replace(",", ".", regex=False))
    if df["amount"].isna().any():
        sys.exit("Some amount values could not be converted")
    rows, expected = len(df), float(df["amount"].sum())
    print(f"Input CSV: {rows:,} rows, {csv_path.stat().st_size / 1000000:.1f} MB")
    print(f"Check: all amounts numeric, total {expected:,.2f} AZN\n")

    formats = [
        (
            "jsonl",
            jsonl_path,
            lambda: df.to_json(jsonl_path, orient="records", lines=True,
                               force_ascii=False, double_precision=15),
            lambda: pd.read_json(jsonl_path, lines=True),
            lambda: pd.read_json(jsonl_path, lines=True)["amount"],
            "full parse (no column projection)",
        ),
        (
            "parquet_snappy",
            snappy_path,
            lambda: df.to_parquet(snappy_path, engine="pyarrow",
                                  compression="snappy", index=False),
            lambda: pd.read_parquet(snappy_path),
            lambda: pd.read_parquet(snappy_path, columns=["amount"]),
            "amount column only",
        ),
        (
            "parquet_zstd",
            zstd_path,
            lambda: df.to_parquet(zstd_path, engine="pyarrow",
                                  compression="zstd", index=False),
            lambda: pd.read_parquet(zstd_path),
            lambda: pd.read_parquet(zstd_path, columns=["amount"]),
            "amount column only",
        ),
    ]

    results = {}
    for name, path, writer, read_all, read_amount, note in formats:
        write_s, write_runs = avg_time(writer)
        full_s, full_runs = avg_time(read_all)
        amount_s, amount_runs = avg_time(read_amount)
        full = read_all()
        check = len(full) == rows and abs(float(full["amount"].sum()) - expected) < 1e-6
        results[name] = {
            "file": path.name,
            "size_mb": round(path.stat().st_size / 1000000, 3),
            "write_s": round(write_s, 4),
            "write_runs_s": write_runs,
            "full_read_s": round(full_s, 4),
            "full_read_runs_s": full_runs,
            "amount_read_s": round(amount_s, 4),
            "amount_read_runs_s": amount_runs,
            "amount_read_note": note,
            "rows_verified": len(full) == rows,
            "amount_sum_verified": abs(float(full["amount"].sum()) - expected) < 1e-6,
        }
        if name.startswith("parquet"):
            results[name]["parquet_metadata"] = parquet_meta(path)
        print(f"{name:15s} {results[name]['size_mb']:7.2f} MB | "
              f"write {write_s:6.3f} s | full read {full_s:6.3f} s | "
              f"amount {amount_s:6.3f} s | check {'OK' if check else 'FAIL'}")

    payload = {
        "student_id": sid,
        "input_csv": {
            "file": csv_path.name,
            "size_mb": round(csv_path.stat().st_size / 1000000, 3),
            "rows": rows,
            "amount_total": expected,
        },
        "formats": results,
        "methodology": {
            "repetitions": REPS,
            "warmup": "one warm-up before each measured operation",
            "write_measure": "DataFrame serialization, CSV parsing excluded",
            "read_cache": "warm OS page cache",
        },
    }
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "formats.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print("\nFormat             Size (MB)  Write (s)  Full read (s)  Amount only (s)")
    print("-" * 72)
    labels = [("JSON Lines", "jsonl"), ("Parquet snappy", "parquet_snappy"),
              ("Parquet zstd", "parquet_zstd")]
    for label, name in labels:
        r = results[name]
        print(f"{label:18s} {r['size_mb']:9.2f} {r['write_s']:10.3f} "
              f"{r['full_read_s']:13.3f} {r['amount_read_s']:16.3f}")
    print("\nNote: JSON Lines has no column projection, so its amount time is a")
    print("full parse. Parquet reads only the amount column.")
    for name in ("parquet_snappy", "parquet_zstd"):
        print(f"{name}: {results[name]['parquet_metadata']}")


if __name__ == "__main__":
    main()
