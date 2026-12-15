# Week 4 report

## Pipeline and API discovery

The mock API returned city Şamaxı with 6 sensors (`S51-1` to `S51-6`) and 144
hourly readings per day. With `per_page=20`, one day has 8 pages. The
discovery run used `curl` and `probe_api.py` and saw status codes 200, 429, and
503. The 429 response carried `Retry-After: 2`.

## Extract and log numbers

The pipeline stores raw responses in `task4/bronze/<date>/page_<n>.json`. The
extract generator reads pages in order. A 200 page is saved. A 429 response
waits for the `Retry-After` value. A 503, another 5xx response, timeout, or
request error uses exponential backoff with jitter. A 4xx client error stops
immediately.

The official backfill log is `task4/logs/pipeline.log`. Across the 7 days:

| Metric | Value |
|---|---:|
| Total requests | 68 |
| Status 200 | 56 |
| Status 429 | 1 |
| Status 503 | 11 |
| Retries | 12 |
| Longest wait | 2.000 s |

The longest wait is the 2 second `Retry-After` from the 429 response. Every
page succeeded and each day produced 144 rows and 8 raw page files.

## Transform and gold

Transform reads the bronze pages and writes typed Silver Parquet with columns
`sensor`, `city`, `ts` (datetime), `temp_c` (float), and `pm25` (float). It
writes 144 rows per day, with 0 duplicate sensor-timestamp rows.

The Gold summary has one row per sensor and day with average temperature,
maximum PM2.5, and the number of hours where PM2.5 was above 35. After the
7-day backfill the gold table has 42 rows. The sensor and day with the most
hours above the threshold is `S51-6` on 2026-11-01 with 10 hours. That day has
average temperature 14.07 and maximum PM2.5 48.0 for `S51-6`.

## Idempotent load

Load writes Gold rows to DuckDB with primary key `(sensor, day)` and
`INSERT ... ON CONFLICT (sensor, day) DO UPDATE`. Running `load.py 2026-11-03`
twice kept the row count at 42 before and after both runs. The second run
updated the same 6 rows for that day instead of appending duplicates.

## Airflow DAG and backfill

The DAG is `week4_<ID>`. It has three BashOperator tasks, `extract`,
`transform`, and `load`, chained in that order. Each command receives `{{ ds }}`.
The DAG has `retries=2` and `retry_delay=5` seconds. A backfill for
2026-11-01 to 2026-11-07 created 7 DAG runs and all 7 finished in Success
state. The task log for `extract` on 2026-11-03 shows a 503 retry and the final
summary.

## Tooling notes

I used `curl -s -o /dev/null -w` to inspect status codes quickly without
parsing the body, and `airflow dags test` to test one logical date before
running the full backfill. The task log and `task4/logs/pipeline.log` made the
retry counts and row counts directly verifiable.
