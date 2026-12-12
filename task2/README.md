# Task 2 - Week 2 assignment

Python for Data Engineering, AzTU, master's program, group M656a.
Student: Rahim. Student ID: 2026201235.

This folder contains the Week 2 dirty data cleaning assignment.

## Files

| File | Purpose |
|---|---|
| `inspect_data.py` | Shows shape, info, missing values and value counts |
| `clean_analyze.py` | Cleans both tables, logs every step, merges and builds the city x month pivot |
| `polars_pipeline.py` | Repeats cleaning and the pivot with the Polars lazy API |
| `cleaning_log.csv` | Row counts and reasons for every cleaning step |
| `REPORT.md` | Short report with the final numbers |
| `DECISIONS.md` | Five decisions and the rejected alternatives |
| `screenshots/` | Five terminal screenshots |

Raw orders and customers files are not committed.

## Data

The instructor's `gen_w2.py` created:

- orders: 61,629 rows
- customers: 2,264 rows

After cleaning and merging:

- orders: 59,639 rows
- customers: 2,235 rows
- dropped orders: 1,990

## Cleaning

The main problems in the data:

- 191 orders have a missing or N/A amount.
- 336 orders have a negative amount.
- 122 orders have an amount above 3,000 AZN.
- 122 orders have a date in 2027.
- 394 order rows and 29 customer rows are duplicate IDs.
- 825 orders point to a customer that does not exist.
- The city column has 11 spellings, the status column has two casings of completed, and phone numbers use three formats.
- 94 customers have no email.

All steps and row counts are in `cleaning_log.csv`. The final cleaned orders
table has 59,639 rows. The merge used `validate="many_to_one"` and found 825
orders without a customer. Those rows were dropped because their city and
revenue cannot be assigned.

## Results

- Completed orders: 29,733
- Completed revenue: 1,362,216.99 AZN
- Top month: November, 117,574.93 AZN
- Top city: Gəncə, 354,255.53 AZN
- Top city-month: Gəncə, November, 32,624.88 AZN
- Median days between first and second order: 9
- Customers with at least two orders: 2,235

Pandas and Polars produced the same pivot with a maximum difference of 0.000000
AZN. In the final run pandas took 0.088 s and Polars took 0.029 s, about 3.01
times faster.

## Run

```bash
.venv/bin/python task2/inspect_data.py 2026201235 orders
.venv/bin/python task2/inspect_data.py 2026201235 customers
.venv/bin/python task2/clean_analyze.py 2026201235 log
.venv/bin/python task2/clean_analyze.py 2026201235 analysis
.venv/bin/python task2/polars_pipeline.py 2026201235
```

## Screenshots

Each screenshot starts with `whoami`, `date`, and `Student ID: 2026201235`.

- `01-orders.png`: orders shape, info, missing values, value counts and three suspicious points
- `02-customers.png`: customers shape, info, missing values and city value counts
- `03-cleaning.png`: cleaning log and row counts
- `04-analysis.png`: merge result, city x month pivot, top values and median days
- `05-polars.png`: pandas and Polars timings, equality check and explain output
