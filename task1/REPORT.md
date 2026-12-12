# Week 1 report

Rahim, Student ID 2026201235, group M656a, 12 December 2026.

## Environment and data

Python 3.15.2, pandas 3.1.2, pyarrow 26.0.1, DuckDB 2.0.1, inside a virtual
environment. The instructor's generator produced 1,179,965 rows and a 51.8 MB
CSV for my ID. The data has 6 categories and 4 stores, and the total amount is
39,088,847.84 AZN.

## (a) Most efficient format

| Format | Size (MB) | Write (s) | Full read (s) | Amount only (s) |
|---|---:|---:|---:|---:|
| CSV input | 51.76 | - | - | - |
| JSON Lines | 119.09 | 2.596 | 4.895 | 5.260 |
| Parquet snappy | 9.74 | 0.241 | 0.063 | 0.011 |
| Parquet zstd | 6.07 | 0.277 | 0.052 | 0.013 |

Parquet zstd is the best choice for this data. It is 8.52 times smaller than
the CSV and 19.6 times smaller than JSON Lines. A full read is about 94 times
faster than JSON Lines, and reading only the amount column is about 402 times
faster. Snappy writes slightly faster (0.241 s against 0.277 s) and reads the
amount column slightly faster (0.011 s against 0.013 s), but zstd saves much
more space at almost the same speed. JSON Lines is 2.30 times larger than the
CSV because it repeats field names and text values and has no column
projection.

## (b) Comma in the store column

The store `Bakı, Nərimanov` appears in 295,197 rows, which is 25.02% of the
file. `csv.writer` puts that value in quotes, and `csv.reader` reads it back as
one field. Every row still has 5 columns, and my script counted 0 rows with a
wrong column count. A manual `line.split(",")` would split the store into two
values and shift the amount and date columns.

## (c) Rows that did not convert to a number

3,453 rows (0.293%) failed a direct `float()` call because they use a decimal
comma, for example `18,88` instead of `18.88`. I replaced the comma with a dot
and converted again, so 0 rows remained unparseable. These rows contain
116,524.20 AZN, or 0.298% of the total. If they were dropped, the total would
be 38,972,323.64 AZN instead of 39,088,847.84 AZN. Removing the comma instead
of replacing it would turn `18,88` into `1888` and inflate those values about
100 times.

## Three methods

Pure Python took 9.25 s and used 13.6 MB RSS. pandas with chunksize 250,000
took 5.94 s and used 196.8 MB RSS. DuckDB with one thread took 0.35 s and used
129.9 MB RSS, and with eight threads it took 0.12 s. All methods produced the
same 24 totals. The largest cell difference was 2.305e-08 AZN, which is only
floating-point summation order.

## Tooling checks

`wc -l`, `wc -c`, `du -h`, and `head -5` let me check the row count, byte size,
disk usage, and first rows without opening the 51.8 MB file in an editor.
`ParquetFile(...).metadata` showed that both Parquet files have 2 row groups
and 5 columns and confirmed SNAPPY and ZSTD compression.
