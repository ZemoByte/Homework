# Decisions

## 1. Used `csv.reader` instead of splitting lines on commas

The store `Bakı, Nərimanov` appears in 295,197 rows (25.02%). `csv.writer`
quotes it as `"Bakı, Nərimanov"`, and `csv.reader` keeps it inside one field. A
manual `line.split(",")` would produce six values instead of five and shift
`amount` and `sold_at`. The final run counted 0 rows with a wrong column count,
so this choice worked.

## 2. Replaced the decimal comma instead of dropping it

3,453 rows (0.293%) used a comma as the decimal separator, for example `18,88`.
I converted them with `text.replace(",", ".")`, and none remained unparseable.
These rows hold 116,524.20 AZN, which is 0.298% of the total. Dropping them
would change the result from 39,088,847.84 to 38,972,323.64 AZN. Removing the
comma instead of replacing it would turn `18,88` into `1888` and inflate those
values about 100 times.

## 3. Used pandas chunks of 250,000 rows instead of the whole file

The file has 1,179,965 rows, so pandas reads it in 5 chunks. The aggregation
only needs 24 category and store totals, and the chunked run peaked at 196.8 MB
RSS. Loading the whole file would put all rows and intermediate Series in
memory at the same time without improving the result. The chunk size still
gives pandas enough rows per call to keep the overhead reasonable.

## 4. Chose Parquet zstd over snappy and JSON Lines

Parquet zstd is 6.07 MB, compared with 9.74 MB for snappy and 119.09 MB for
JSON Lines. Its full read is 0.052 s (snappy 0.063 s, JSON Lines 4.895 s), and
its amount-only read is 0.013 s (snappy 0.011 s, JSON Lines 5.260 s). Snappy
writes a little faster (0.241 s against 0.277 s), so it is a good choice for a
write-heavy pipeline. For a file that is read repeatedly, zstd is better
because it is 1.60 times smaller than snappy with almost the same read speed.
JSON Lines was rejected because it is 2.30 times larger than the CSV and about
94 times slower to read in full.
