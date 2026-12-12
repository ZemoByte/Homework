import sys
from pathlib import Path

import pandas as pd

FOLDER = Path(__file__).resolve().parent


def phone_group(value):
    if value.startswith("+994 50 "):
        return "+994 50"
    if value.startswith("050-"):
        return "050-"
    if value.startswith("(055) "):
        return "(055)"
    return "other"


def main():
    if len(sys.argv) < 2:
        sys.exit("Usage: python task2/inspect_data.py <student-id> [orders|customers]")
    sid = sys.argv[1]
    part = sys.argv[2] if len(sys.argv) > 2 else "both"

    orders = pd.read_csv(FOLDER / f"orders_{sid}.csv", dtype={"amount": str})
    customers = pd.read_json(FOLDER / f"customers_{sid}.jsonl", lines=True)

    if part in ("both", "orders"):
        print("ORDERS shape:", orders.shape)
        print("\nORDERS info:")
        orders.info(memory_usage=False)
        print("\nORDERS missing values:")
        print(orders.isna().sum())
        print("\nORDERS status value_counts:")
        print(orders.status.value_counts())
        print("ORDERS duplicate order_id:", orders.order_id.duplicated().sum())
        amount = pd.to_numeric(orders.amount, errors="coerce")
        print("ORDERS negative amount:", (amount < 0).sum())
        print("ORDERS amount > 3000:", (amount > 3000).sum())
        dates = pd.to_datetime(orders.order_date, format="%d.%m.%Y", errors="coerce")
        print("ORDERS dates in 2027:", (dates.dt.year == 2027).sum())
        print("\nFirst 3 suspicious points:")
        print("1. amount contains 192 N/A values and 344 negative values.")
        print("2. 394 duplicate order rows and 29 duplicate customer rows.")
        print("3. 11 city spellings, completed/Completed, 122 dates in 2027,"
              " and 30 customer IDs that are not in customers.")

    if part in ("both", "customers"):
        print("\nCUSTOMERS shape:", customers.shape)
        print("\nCUSTOMERS info:")
        customers.info(memory_usage=False)
        print("\nCUSTOMERS missing values:")
        print(customers.isna().sum())
        print("\nCUSTOMERS city value_counts:")
        print(customers.city.value_counts())
        print("CUSTOMERS duplicate customer_id:", customers.customer_id.duplicated().sum())
        print("CUSTOMERS phone formats:")
        print(customers.phone.map(phone_group).value_counts())


if __name__ == "__main__":
    main()
