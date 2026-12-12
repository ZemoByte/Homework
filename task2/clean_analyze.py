import re
import sys
from pathlib import Path

import pandas as pd

FOLDER = Path(__file__).resolve().parent
CITY_MAP = {
    "bakı": "Bakı",
    "baku": "Bakı",
    "baki": "Bakı",
    "gəncə": "Gəncə",
    "gence": "Gəncə",
    "ganja": "Gəncə",
    "sumqayıt": "Sumqayıt",
    "sumgait": "Sumqayıt",
    "lənkəran": "Lənkəran",
    "lankaran": "Lənkəran",
}


def normalize_city(value):
    key = value.strip().casefold()
    return CITY_MAP.get(key, value.strip())


def normalize_phone(value):
    digits = re.sub(r"\D", "", value)
    if digits.startswith("0"):
        digits = "994" + digits[1:]
    return "+" + digits


def add_log(log, step, before, after, affected, reason):
    log.append({
        "addım": step,
        "əvvəl_sətir": before,
        "sonra_sətir": after,
        "təsir_edən_sətir": affected,
        "səbəb": reason,
    })


def run_pandas(sid, write_log=True, full=True):
    orders = pd.read_csv(FOLDER / f"orders_{sid}.csv", dtype={"amount": str})
    customers = pd.read_json(FOLDER / f"customers_{sid}.jsonl", lines=True)
    orders_raw = len(orders)
    customers_raw = len(customers)
    log = []

    before = len(customers)
    customers = customers.drop_duplicates(subset=["customer_id"], keep="first")
    add_log(log, "customers: duplicate IDs", before, len(customers),
            before - len(customers), "duplicate customer_id")

    missing_email = int(customers.email.isna().sum())
    customers["email"] = customers.email.fillna("unknown@example.com")
    add_log(log, "customers: missing email", len(customers), len(customers),
            missing_email, "empty email")

    fixed_city = customers.city.map(normalize_city)
    changed_city = int((fixed_city != customers.city).sum())
    customers["city"] = fixed_city
    add_log(log, "customers: city spellings", len(customers), len(customers),
            changed_city, "11 spellings for 4 cities")

    fixed_phone = customers.phone.map(normalize_phone)
    changed_phone = int((fixed_phone != customers.phone).sum())
    customers["phone"] = fixed_phone
    add_log(log, "customers: phone formats", len(customers), len(customers),
            changed_phone, "3 phone formats")

    before = len(orders)
    orders = orders.drop_duplicates(subset=["order_id"], keep="first")
    add_log(log, "orders: duplicate IDs", before, len(orders),
            before - len(orders), "duplicate order_id")

    before = len(orders)
    orders["amount"] = pd.to_numeric(orders.amount, errors="coerce")
    missing_amount = int(orders.amount.isna().sum())
    orders = orders.dropna(subset=["amount"])
    add_log(log, "orders: missing amount", before, len(orders),
            missing_amount, "N/A amount")

    before = len(orders)
    negative = orders.amount < 0
    orders = orders[~negative]
    add_log(log, "orders: negative amount", before, len(orders),
            int(negative.sum()), "amount below zero")

    before = len(orders)
    outlier = orders.amount > 3000
    orders = orders[~outlier]
    add_log(log, "orders: amount outliers", before, len(orders),
            int(outlier.sum()), "amount above 3000")

    before = len(orders)
    orders["order_date"] = pd.to_datetime(orders.order_date, format="%d.%m.%Y", errors="coerce")
    future = orders.order_date > pd.Timestamp("2026-12-31")
    orders = orders[~future]
    add_log(log, "orders: future dates", before, len(orders),
            int(future.sum()), "date in 2027")

    before = len(orders)
    fixed_status = orders.status.str.strip().str.lower()
    changed_status = int((fixed_status != orders.status).sum())
    orders["status"] = fixed_status
    add_log(log, "orders: status case", len(orders), len(orders),
            changed_status, "completed and Completed")

    before = len(orders)
    merged = orders.merge(customers, on="customer_id", how="left",
                          validate="many_to_one", indicator=True)
    unmatched = int((merged["_merge"] == "left_only").sum())
    merged = merged[merged["_merge"] == "both"].drop(columns="_merge")
    add_log(log, "merge: missing customer", before, len(merged),
            unmatched, "customer_id not found")

    cents = merged.amount * 100
    too_precise = int(((cents - cents.round()).abs() > 1e-6).sum())
    add_log(log, "orders: precision check", len(merged), len(merged),
            too_precise, "2 decimals checked")

    completed = merged[merged.status == "completed"].assign(
        month=merged.order_date.dt.month
    )
    pivot = completed.pivot_table(
        index="city", columns="month", values="amount", aggfunc="sum", fill_value=0
    )
    pivot = pivot.reindex(index=["Bakı", "Gəncə", "Lənkəran", "Sumqayıt"],
                          columns=range(1, 13), fill_value=0)

    stats = {}
    if full:
        ordered = merged.sort_values(["customer_id", "order_date"], kind="stable")
        first_two = ordered.groupby("customer_id", sort=False).head(2).copy()
        first_two["rank"] = first_two.groupby("customer_id", sort=False).cumcount() + 1
        wide = first_two.pivot(index="customer_id", columns="rank", values="order_date")
        days = (wide[2] - wide[1]).dt.days.dropna()

        month_totals = pivot.sum(axis=0)
        city_totals = pivot.sum(axis=1)
        pairs = pivot.stack()
        stats = {
            "orders_raw": orders_raw,
            "orders_clean": len(merged),
            "orders_dropped": orders_raw - len(merged),
            "customers_raw": customers_raw,
            "customers_clean": len(customers),
            "unmatched": unmatched,
            "completed": int((merged.status == "completed").sum()),
            "median_days": float(days.median()),
            "customers_two_orders": int(len(days)),
            "top_month": int(month_totals.idxmax()),
            "top_month_value": float(month_totals.max()),
            "top_city": city_totals.idxmax(),
            "top_city_value": float(city_totals.max()),
            "top_pair": pairs.idxmax(),
            "top_pair_value": float(pairs.max()),
            "total_revenue": float(pivot.values.sum()),
        }

    log_frame = pd.DataFrame(log)
    if write_log:
        log_frame.to_csv(FOLDER / "cleaning_log.csv", index=False, encoding="utf-8")
    return merged, pivot, log_frame, stats


def main():
    if len(sys.argv) < 2:
        sys.exit("Usage: python task2/clean_analyze.py <student-id> [log|analysis]")
    sid = sys.argv[1]
    mode = sys.argv[2] if len(sys.argv) > 2 else "both"
    merged, pivot, log_frame, stats = run_pandas(sid, write_log=True)

    if mode in ("both", "log"):
        print("Cleaning log")
        print(log_frame.to_string(index=False))
        print()
        print(f"Orders: {stats['orders_raw']:,} -> {stats['orders_clean']:,} "
              f"(dropped {stats['orders_dropped']:,})")
        print(f"Customers: {stats['customers_raw']:,} -> {stats['customers_clean']:,}")

    if mode in ("both", "analysis"):
        print()
        print("Merge and analysis")
        print(f"Orders without a customer: {stats['unmatched']:,}")
        print(f"Final rows: {stats['orders_clean']:,}")
        print(f"Completed orders: {stats['completed']:,}")
        print(f"Completed revenue: {stats['total_revenue']:,.2f} AZN")
        print()
        print("City x month revenue (completed only)")
        print(pivot.round(2).to_string())
        print()
        print(f"Top month: {stats['top_month']} ({stats['top_month_value']:,.2f} AZN)")
        print(f"Top city: {stats['top_city']} ({stats['top_city_value']:,.2f} AZN)")
        print(f"Top city-month: {stats['top_pair'][0]}, month {stats['top_pair'][1]} "
              f"({stats['top_pair_value']:,.2f} AZN)")
        print()
        print(f"Median days between first and second order: {stats['median_days']:.0f}")
        print(f"Customers with two or more orders: {stats['customers_two_orders']:,}")


if __name__ == "__main__":
    main()
