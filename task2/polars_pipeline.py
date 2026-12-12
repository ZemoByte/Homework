import sys
import time
from datetime import date
from pathlib import Path

import polars as pl

from clean_analyze import run_pandas

FOLDER = Path(__file__).resolve().parent


def clean_customers(sid):
    city = pl.col("city").str.strip_chars().str.to_lowercase()
    fixed_city = (
        pl.when(city.is_in(["bakı", "baku", "baki"])).then(pl.lit("Bakı"))
        .when(city.is_in(["gəncə", "gence", "ganja"])).then(pl.lit("Gəncə"))
        .when(city.is_in(["sumqayıt", "sumgait"])).then(pl.lit("Sumqayıt"))
        .when(city.is_in(["lənkəran", "lankaran"])).then(pl.lit("Lənkəran"))
        .otherwise(pl.col("city").str.strip_chars())
    )
    return (
        pl.scan_ndjson(FOLDER / f"customers_{sid}.jsonl")
        .unique(subset=["customer_id"], keep="first")
        .with_columns(
            pl.col("email").fill_null("unknown@example.com"),
            fixed_city.alias("city"),
            pl.col("phone").str.replace_all(r"\D", "").alias("digits"),
        )
        .with_columns(
            pl.when(pl.col("digits").str.starts_with("0"))
            .then(pl.concat_str([pl.lit("994"), pl.col("digits").str.slice(1)]))
            .otherwise(pl.col("digits"))
            .alias("digits")
        )
        .with_columns(
            pl.concat_str([pl.lit("+"), pl.col("digits")]).alias("phone")
        )
        .select(["customer_id", "city", "email", "phone"])
    )


def clean_orders(sid):
    return (
        pl.scan_csv(FOLDER / f"orders_{sid}.csv",
                    schema_overrides={"amount": pl.String})
        .unique(subset=["order_id"], keep="first")
        .with_columns(pl.col("amount").cast(pl.Float64, strict=False))
        .filter(pl.col("amount").is_not_null())
        .filter(pl.col("amount") >= 0)
        .filter(pl.col("amount") <= 3000)
        .with_columns(
            pl.col("order_date").str.strptime(pl.Date, "%d.%m.%Y", strict=False)
        )
        .filter(pl.col("order_date").is_not_null())
        .filter(pl.col("order_date") <= pl.lit(date(2026, 12, 31)))
        .with_columns(pl.col("status").str.strip_chars().str.to_lowercase())
    )


def build_lazy(sid):
    customers = clean_customers(sid)
    orders = clean_orders(sid)
    merged = orders.join(
        customers.select(["customer_id", "city"]),
        on="customer_id",
        how="left",
    ).filter(pl.col("city").is_not_null())
    return (
        merged.with_columns(pl.col("order_date").dt.month().alias("month"))
        .filter(pl.col("status") == "completed")
        .group_by(["city", "month"])
        .agg(pl.col("amount").sum().alias("revenue"))
        .pivot(on="month", on_columns=list(range(1, 13)), index="city",
               values="revenue", aggregate_function="sum")
        .fill_null(0)
    )


def time_three(func):
    times = []
    for _ in range(3):
        started = time.perf_counter()
        func()
        times.append(time.perf_counter() - started)
    return sum(times) / 3, times


def main():
    if len(sys.argv) < 2:
        sys.exit("Usage: python task2/polars_pipeline.py <student-id>")
    sid = sys.argv[1]

    orders = clean_orders(sid)
    customers = clean_customers(sid)
    unmatched = (
        orders.join(customers.select(["customer_id"]), on="customer_id", how="anti")
        .select(pl.len())
        .collect()
        .item()
    )
    matched = (
        orders.join(customers.select(["customer_id", "city"]),
                    on="customer_id", how="left")
        .filter(pl.col("city").is_not_null())
        .select(pl.len())
        .collect()
        .item()
    )

    plan = build_lazy(sid).explain(optimized=True)

    pandas_time, pandas_runs = time_three(
        lambda: run_pandas(sid, write_log=False, full=False)
    )
    polars_time, polars_runs = time_three(
        lambda: build_lazy(sid).collect()
    )

    pandas_merged, pandas_pivot, _, _ = run_pandas(sid, write_log=False, full=False)
    polars_pivot = build_lazy(sid).collect().to_pandas().set_index("city")
    polars_pivot.columns = [int(c) for c in polars_pivot.columns]
    polars_pivot = polars_pivot.reindex(
        index=pandas_pivot.index, columns=pandas_pivot.columns, fill_value=0
    )
    max_diff = float((polars_pivot - pandas_pivot).abs().max().max())

    print(f"Pandas time:  {pandas_time:.3f} s  runs {pandas_runs}")
    print(f"Polars time:  {polars_time:.3f} s  runs {polars_runs}")
    print(f"Speed ratio:  {pandas_time / polars_time:.2f}x")
    print(f"Final rows:   pandas {len(pandas_merged):,} polars {matched:,}")
    print(f"Unmatched:    {unmatched:,}")
    print(f"Pivot shape:  {polars_pivot.shape}")
    print(f"Max difference: {max_diff:.6f} AZN")
    print("\nPolars explain (first 12 lines):")
    for line in plan.splitlines()[:12]:
        print(line[:120])


if __name__ == "__main__":
    main()
