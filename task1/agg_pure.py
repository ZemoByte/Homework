import csv
import json
import sys
import time
import tracemalloc
from collections import defaultdict
from pathlib import Path

FOLDER = Path(__file__).resolve().parent


def parse_amount(text):
    try:
        return float(text), "ok"
    except ValueError:
        pass
    if "," in text:
        try:
            return float(text.replace(",", ".")), "comma"
        except ValueError:
            pass
    return None, "bad"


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
        sys.exit("Usage: python task1/agg_pure.py <student-id>")
    sid = sys.argv[1]
    path = FOLDER / f"sales_{sid}.csv"
    if not path.exists():
        sys.exit(f"File not found: {path}. Run: python gen_w1.py {sid}")

    totals = defaultdict(float)
    rows = direct = comma = bad = wrong = 0
    examples = []

    tracemalloc.start()
    started = time.perf_counter()

    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
        col = {name: i for i, name in enumerate(header)}
        for row in reader:
            rows += 1
            if len(row) != len(header):
                wrong += 1
                continue
            amount, status = parse_amount(row[col["amount"]])
            if status == "bad":
                bad += 1
                continue
            if status == "ok":
                direct += 1
            else:
                comma += 1
                if len(examples) < 5:
                    examples.append(row[col["amount"]])
            totals[(row[col["category"]], row[col["store"]])] += amount

    elapsed = time.perf_counter() - started
    _, heap_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    aggregates = [
        {"category": category, "store": store, "total": total}
        for (category, store), total in sorted(totals.items())
    ]
    result = {
        "method": "pure-python-csv",
        "student_id": sid,
        "file": path.name,
        "file_size_mb": path.stat().st_size / 1000000,
        "rows": rows,
        "direct_numeric_rows": direct,
        "comma_decimal_rows": comma,
        "unparseable_rows": bad,
        "wrong_column_rows": wrong,
        "comma_examples": examples,
        "categories": len({key[0] for key in totals}),
        "stores": len({key[1] for key in totals}),
        "combinations": len(totals),
        "aggregates": aggregates,
        "total_amount": sum(totals.values()),
        "duration_s": round(elapsed, 4),
        "tracemalloc_peak_mb": round(heap_peak / 1000000, 3),
        "peak_rss_mb": round(peak_rss_mb() or 0, 1),
    }

    (FOLDER / "results").mkdir(exist_ok=True)
    (FOLDER / "results" / "pure.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(f"File:                  {path.name} ({result['file_size_mb']:.1f} MB)")
    print(f"Rows:                  {rows:,}")
    print(f"Direct numeric:        {direct:,}")
    print(f"Comma decimals fixed:  {comma:,} ({', '.join(examples)})")
    print(f"Unparseable:           {bad:,}")
    print(f"Wrong column count:    {wrong:,}")
    print(f"Categories x stores:   {result['categories']} x {result['stores']} = {len(totals)}")
    print(f"Total amount:          {result['total_amount']:,.2f} AZN")
    print(f"Duration:              {elapsed:.2f} s")
    print(f"tracemalloc peak:      {heap_peak / 1000000:.2f} MB")
    print(f"RSS peak:              {result['peak_rss_mb']:.1f} MB")


if __name__ == "__main__":
    main()
