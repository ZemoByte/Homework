# Task 4 - Week 4 assignment

Python for Data Engineering, AzTU, master's program.

The instructor's mock API returns hourly air readings for one day. It fails
randomly with 429 and 503, so the pipeline retries with backoff, saves raw
bronze pages, builds typed silver Parquet, computes a gold sensor-day summary,
and upserts the result into DuckDB.

## Files

| File | Purpose |
|---|---|
| `src/common.py` | Paths, API settings, retry settings, logger |
| `src/probe_api.py` | API discovery: city, sensors, pages, status codes |
| `src/extract.py` | Paginated extract with retries, Retry-After, bronze JSON |
| `src/transform.py` | Silver Parquet and gold sensor-day Parquet |
| `src/load.py` | Idempotent DuckDB upsert with ON CONFLICT |
| `dags/week4_<ID>.py` | Airflow DAG `week4_<ID>` with extract, transform, load |
| `logs/pipeline.log` | Committed pipeline log used for the report numbers |
| `REPORT.md` | Results, log counts, index and injection evidence |
| `DECISIONS.md` | Retry, idempotency, partitioning and DAG decisions |
| `screenshots/` | Terminal and Airflow screenshots |

Bronze, silver, gold Parquet and the DuckDB file are not committed.

## Run

Start the instructor's mock API with the student ID, then run a day:

```bash
python task4/src/extract.py 2026-11-03
python task4/src/transform.py 2026-11-03
python task4/src/load.py 2026-11-03
```

The extract retries failed pages and saves raw responses under
`task4/bronze/<date>/page_<n>.json`. Transform writes typed Parquet and the
gold summary. Load upserts by `(sensor, day)`.

## Airflow

The DAG is `week4_<ID>`. It has three BashOperator tasks: extract, transform,
load. Each task uses `ds` and the DAG has retries configured. Backfill the week
2026-11-01 to 2026-11-07:

```bash
airflow dags unpause week4_<ID>
airflow backfill create --dag-id week4_<ID> \
  --from-date 2026-11-01 --to-date 2026-11-07
```

Airflow 3.4 was installed in a separate virtual environment because its
dependencies conflict with the analysis environment. The DAG calls the
analysis environment Python by absolute path.

## Results

- City: Şamaxı, sensors: 6 (`S51-1` to `S51-6`)
- Readings per day: 144, pages at `per_page=20`: 8
- Gold rows: 42 (6 sensors x 7 days)
- Top sensor/day: `S51-6` on 2026-11-01 with 10 hours above PM2.5 35
- Pipeline log: 68 requests, 1 x 429, 11 x 503, 12 retries, max wait 2.000 s
- Idempotency: loading 2026-11-03 twice kept `COUNT(*)` at 42
- Airflow backfill: 7 successful runs for 2026-11-01 to 2026-11-07

## Screenshots

- `01-api-discovery.png`: city, sensors, pages, status codes
- `02-pipeline-log.png`: extract summaries and retry lines from the log
- `03-idempotency.png`: two loads with unchanged row count
- `04-airflow-graph.png`: DAG graph view
- `05-airflow-runs.png`: 7 successful DAG runs
- `06-airflow-task-log.png`: extract task log
