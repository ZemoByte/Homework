import json
import sys
import time
import tracemalloc
from pathlib import Path

import pandas as pd

FOLDER = Path(__file__).resolve().parent
RESULTS = FOLDER / "results"
CHUNK_SIZE = 250000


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
    if len(sys.argv) < 2:
        sys.exit("Usage: python task3/agg_pandas.py <student-id>")
    sid = sys.argv[1]
    path = FOLDER / f"sales_{sid}.csv"
    if not path.exists():
        sys.exit(f"File not found: {path}. Run: python gen_w1.py {sid}")

    totals = None
    rows = comma = bad = 0

    tracemalloc.start()
    started = time.perf_counter()

    for chunk in pd.read_csv(path, chunksize=CHUNK_SIZE, dtype={"amount": str}):
        rows += len(chunk)
        raw = chunk["amount"]
        numbers = pd.to_numeric(raw, errors="coerce")
        mask = numbers.isna()
        fixed = pd.to_numeric(raw[mask].str.replace(",", ".", regex=False),
                              errors="coerce")
        bad += int(fixed.isna().sum())
        comma += int(mask.sum() - fixed.isna().sum())
        numbers[mask] = fixed
        part = chunk.assign(amount=numbers).groupby(
            ["category", "store"], sort=False
        )["amount"].sum()
        totals = part if totals is None else totals.add(part, fill_value=0.0)

    elapsed = time.perf_counter() - started
    _, heap_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    totals = totals.sort_index()
    result = {
        "method": "pandas-chunksize",
        "student_id": sid,
        "file": path.name,
        "chunk_size": CHUNK_SIZE,
        "rows": rows,
        "comma_decimal_rows": comma,
        "unparseable_rows": bad,
        "categories": len({key[0] for key in totals.index}),
        "stores": len({key[1] for key in totals.index}),
        "combinations": len(totals),
        "aggregates": [
            {"category": key[0], "store": key[1], "total": float(value)}
            for key, value in totals.items()
        ],
        "total_amount": float(totals.sum()),
        "duration_s": round(elapsed, 4),
        "tracemalloc_peak_mb": round(heap_peak / 1000000, 3),
        "peak_rss_mb": round(peak_rss_mb() or 0, 1),
    }

    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "pandas.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(f"Method:                pandas, chunksize={CHUNK_SIZE:,}")
    print(f"Rows:                  {rows:,}")
    print(f"Comma decimals fixed:  {comma:,}")
    print(f"Unparseable:           {bad:,}")
    print(f"Categories x stores:   {result['categories']} x {result['stores']} = {result['combinations']}")
    print(f"Total amount:          {result['total_amount']:,.2f} AZN")
    print(f"Duration:              {elapsed:.2f} s")
    print(f"tracemalloc peak:      {heap_peak / 1000000:.2f} MB")
    print(f"RSS peak:              {result['peak_rss_mb']:.1f} MB")


if __name__ == "__main__":
    main()
