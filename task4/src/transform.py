import json
import sys

import pandas as pd

from common import BRONZE, GOLD, SILVER, get_logger

log = get_logger("transform")


def main():
    if len(sys.argv) < 2:
        sys.exit("Usage: python task4/src/transform.py <YYYY-MM-DD>")
    date = sys.argv[1]
    folder = BRONZE / date
    files = sorted(folder.glob("page_*.json"), key=lambda path: int(path.stem.split("_")[1]))
    if not files:
        raise SystemExit(f"No bronze files for {date}")

    rows = []
    for path in files:
        payload = json.loads(path.read_text(encoding="utf-8"))
        rows.extend(payload.get("items", []))

    frame = pd.DataFrame(rows)
    required = ["sensor", "city", "ts", "temp_c", "pm25"]
    missing = [column for column in required if column not in frame.columns]
    if missing:
        raise SystemExit(f"Missing columns: {missing}")

    frame = frame[required].copy()
    frame["sensor"] = frame["sensor"].astype("string")
    frame["city"] = frame["city"].astype("string")
    frame["ts"] = pd.to_datetime(frame["ts"], errors="raise")
    frame["temp_c"] = pd.to_numeric(frame["temp_c"], errors="raise").astype("float64")
    frame["pm25"] = pd.to_numeric(frame["pm25"], errors="raise").astype("float64")

    duplicates = int(frame.duplicated(subset=["sensor", "ts"]).sum())
    if duplicates:
        frame = frame.drop_duplicates(subset=["sensor", "ts"], keep="first")
        log.warning("transform_duplicates date=%s dropped=%s", date, duplicates)

    SILVER.mkdir(parents=True, exist_ok=True)
    silver_path = SILVER / f"readings_{date}.parquet"
    frame.to_parquet(silver_path, index=False, engine="pyarrow")

    gold = frame.groupby("sensor", as_index=False).agg(
        avg_temp=("temp_c", "mean"),
        max_pm25=("pm25", "max"),
        hours_pm25_gt35=("pm25", lambda values: int((values > 35).sum())),
    )
    gold["avg_temp"] = gold["avg_temp"].round(2)
    gold["max_pm25"] = gold["max_pm25"].round(2)
    gold["day"] = date
    gold = gold[["sensor", "day", "avg_temp", "max_pm25", "hours_pm25_gt35"]]

    GOLD.mkdir(parents=True, exist_ok=True)
    gold_path = GOLD / f"gold_{date}.parquet"
    gold.to_parquet(gold_path, index=False, engine="pyarrow")

    log.info(
        "transform_summary date=%s pages=%s silver_rows=%s gold_rows=%s sensors=%s duplicates=%s",
        date, len(files), len(frame), len(gold), gold["sensor"].nunique(), duplicates,
    )
    print(
        f"Transform {date}: pages={len(files)} silver_rows={len(frame)} "
        f"gold_rows={len(gold)} sensors={gold['sensor'].nunique()}"
    )


if __name__ == "__main__":
    main()
