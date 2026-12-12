import json
from pathlib import Path

FOLDER = Path(__file__).resolve().parent
RESULTS = FOLDER / "results"


def load(path):
    if not path.exists():
        raise SystemExit(f"Missing result file: {path}. Run the matching script first.")
    return json.loads(path.read_text(encoding="utf-8"))


def keyed(aggregates):
    return {(item["category"], item["store"]): item["total"] for item in aggregates}


def main():
    pure = load(FOLDER / "results" / "pure.json")
    pandas_result = load(RESULTS / "pandas.json")
    duckdb_result = load(RESULTS / "duckdb.json")
    ids = {pure["student_id"], pandas_result["student_id"], duckdb_result["student_id"]}
    if len(ids) != 1:
        raise SystemExit(f"Mixed student IDs: {ids}")

    methods = [
        ("Pure Python (csv)", pure),
        ("pandas chunksize", pandas_result),
        ("DuckDB (1 thread)", duckdb_result),
    ]
    if (RESULTS / "duckdb_8t.json").exists():
        methods.append(("DuckDB (8 threads)", load(RESULTS / "duckdb_8t.json")))

    base = keyed(pure["aggregates"])
    print(f"Student ID: {pure['student_id']}")
    print(f"Rows: {pure['rows']:,}")
    print(f"Combinations: {len(base)} (category x store)\n")
    print(f"{'Method':<22} {'Time (s)':>11} {'tracemalloc (MB)':>18} {'RSS (MB)':>10}")
    print("-" * 65)
    for label, result in methods:
        print(f"{label:<22} {result['duration_s']:>11.2f} "
              f"{result['tracemalloc_peak_mb']:>18.2f} {result['peak_rss_mb']:>10.1f}")

    print()
    all_ok = True
    max_diffs = []
    for label, result in methods:
        current = keyed(result["aggregates"])
        rows_ok = result["rows"] == pure["rows"] and set(current) == set(base)
        max_diff = max((abs(current[key] - base[key]) for key in base), default=0.0)
        max_diffs.append(max_diff)
        all_ok = all_ok and rows_ok and max_diff < 1e-6
        total_diff = abs(result["total_amount"] - pure["total_amount"])
        print(f"{label}: rows {'OK' if rows_ok else 'FAIL'}, "
              f"max cell diff {max_diff:.3e} AZN, total diff {total_diff:.3e} AZN")

    print(f"\nResult: {'identical within floating-point rounding' if all_ok else 'DIFFERENT'}")
    print(f"Grand total: {pure['total_amount']:,.2f} AZN")
    fastest = min(methods, key=lambda item: item[1]["duration_s"])[0]
    lightest = min(methods, key=lambda item: item[1]["peak_rss_mb"])[0]
    print(f"Fastest: {fastest}")
    print(f"Lowest RSS: {lightest}")

    lines = [
        "# Three-method comparison",
        "",
        f"Student ID: **{pure['student_id']}** | rows: **{pure['rows']:,}** | "
        f"combinations: **{len(base)}**",
        "",
        "| Method | Time (s) | tracemalloc peak (MB) | RSS peak (MB) |",
        "|---|---:|---:|---:|",
    ]
    for label, result in methods:
        lines.append(f"| {label} | {result['duration_s']:.2f} | "
                     f"{result['tracemalloc_peak_mb']:.2f} | {result['peak_rss_mb']:.1f} |")
    lines += [
        "",
        f"All methods produced the same 24 totals: **{all_ok}**. "
        f"Largest cell difference: {max(max_diffs):.3e} AZN.",
        "",
        f"- Fastest: **{fastest}**",
        f"- Lowest memory (RSS): **{lightest}**",
        "",
        "`tracemalloc` measures the Python heap only. Native memory used by pandas "
        "and DuckDB is visible in the RSS column. DuckDB was measured with 1 thread "
        "for a fair single-thread comparison. The 8-thread run is a reference.",
        "",
    ]
    (RESULTS / "comparison.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
