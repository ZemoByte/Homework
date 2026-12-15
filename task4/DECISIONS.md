# Decisions

## 1. Retry policy: 6 attempts, exponential backoff with jitter, Retry-After

Each page request has a 5 second timeout and up to 6 attempts. A 429 response
is retried after the `Retry-After` header value, which was 2 seconds. A 503 or
network error uses an exponential wait starting at 0.5 seconds, doubling each
attempt, capped at 8 seconds, with random jitter up to half the delay. A 4xx
client error fails immediately. I rejected a fixed 1 second wait because many
clients retrying together would hit the server again at the same time. I
rejected unlimited retries because a dead server would hang the task. In the
official log, 68 requests produced 1 x 429, 11 x 503, 12 retries and a maximum
wait of 2.000 seconds.

## 2. Idempotency: DuckDB primary key and ON CONFLICT UPDATE

The Gold table has primary key `(sensor, day)`. Load executes
`INSERT INTO gold ... ON CONFLICT (sensor, day) DO UPDATE SET ...`. I rejected
delete-then-insert because the table would be temporarily empty or partial if
a run failed between the two statements. I rejected an append-only table
because re-running a day would duplicate the 6 sensor rows. Loading
2026-11-03 twice kept the count at 42 before and after both runs.

## 3. Partitioning: one bronze folder per date and page files

Raw responses are stored as `bronze/<date>/page_<n>.json`, and Silver and Gold
Parquet files are also split by date. The DAG passes `ds`, so each backfill run
reads and writes only its own date. I rejected one large file for all dates
because replaying one failed day would require rewriting the whole file and
could mix good and bad runs. Page files also preserve the raw API response for
auditing.

## 4. Orchestration: three BashOperator tasks with per-task retries

The DAG runs extract, transform, and load as separate tasks. I rejected a
single monolithic Python task because a failure in any stage would rerun the
whole day, and the Airflow graph and task log would not show which stage
failed. Separate tasks allow Airflow to retry a failed stage, show the graph
clearly, and keep the stage logs separate. The DAG uses `retries=2` with a 5
second delay, plus the retry logic inside extract for transient API responses.
