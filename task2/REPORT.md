# Week 2 report

Rahim, Student ID 2026201235, group M656a, 12 December 2026.

## Row counts

The raw files contain 61,629 order rows and 2,264 customer rows. After cleaning
and merging, 59,639 orders and 2,235 customers remain. In total, 1,990 order
rows were removed.

| Removed group | Rows | Reason |
|---|---:|---|
| duplicate orders | 394 | same order_id appeared more than once |
| missing amount | 191 | amount was empty or N/A, so revenue cannot be computed |
| negative amount | 336 | amount below zero is not a valid sale |
| amount outliers | 122 | amount above 3,000 AZN, about 500 times a normal sale |
| future dates | 122 | order date in 2027 |
| orders without customer | 825 | customer_id not found in the cleaned customer table |

The customer table lost 29 duplicate IDs. 94 missing emails were filled with
`unknown@example.com`, 1,390 city values were normalized, and all 2,235 phone
numbers were rewritten in one format.

## Six quality dimensions

- Completeness: 191 order amounts and 94 customer emails were missing.
- Uniqueness: 394 duplicate order rows and 29 duplicate customer rows.
- Accuracy: 336 negative amounts and 122 extreme amounts.
- Consistency: 15,056 status values and 1,390 city values had different casings or spellings. Phone numbers used three formats.
- Timeliness: 122 orders had a date in 2027.
- Precision: all 59,639 final amounts have at most two decimal places. I checked this by multiplying the amounts by 100 and comparing with the rounded value. No amount failed.

## Outliers

I removed the 122 amounts above 3,000 AZN. The next highest amount is 2,855 AZN,
so there is a clear gap before the extreme group. These values are about 500
times a normal sale, which matches a data entry error. Keeping them would add
about 2.84 million AZN of fake revenue and would make the top city and month
depend on a few bad rows.

## Merge

Before merging, I dropped duplicate customer IDs. This made `customer_id`
unique and allowed `validate="many_to_one"` to pass. The merge with
`indicator=True` found 825 orders whose customer was not in the customer table.
I dropped them because their city cannot be determined, and the city x month
revenue would otherwise need an invented city. They are counted separately in
the cleaning log.

## Analysis

The completed orders produced 1,362,216.99 AZN. November is the top month with
117,574.93 AZN. Gəncə is the top city with 354,255.53 AZN. The top city-month
pair is Gəncə in November with 32,624.88 AZN. The median time between a
customer's first and second order is 9 days. All 2,235 customers have at least
two orders.

## pandas and Polars

The Polars version uses `scan_csv`, `scan_ndjson`, lazy filters, a lazy join,
a group by, and a lazy pivot. Both versions produce the same 4 x 12 pivot with a
maximum difference of 0.000000 AZN. In the final run pandas took 0.088 s and
Polars took 0.029 s, so Polars was about 3.01 times faster.

The optimized Polars plan shows the two-level aggregation before the pivot:

```
AGGREGATE
  [col("amount").sum().alias("revenue")] BY [col("city"), col("month")]
  FROM
  simple π 3/3 ["city", "month", "amount"]
```

## What I checked

I used `orders.sample(15, random_state=1)` to look at rows from the middle of
the file, not only the first rows. That sample showed an extreme amount of
38,020 AZN and mixed status values. I also used
`lf.explain(optimized=True)` to confirm that Polars pushes the filters and the
join below the aggregation.
