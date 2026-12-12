# Decisions

## 1. Dropped missing amounts instead of filling them

191 orders had an empty or N/A amount. I dropped them. Filling with the median
would create revenue that never existed, and the report would no longer match
the raw orders. Dropping them is visible in `cleaning_log.csv` and keeps the
revenue total honest.

## 2. Dropped negative amounts instead of taking their absolute value

336 orders had a negative amount. I dropped them because there is no refund
status in the data, so a negative sale cannot be explained. Using the absolute
value would turn a bad row into a normal sale and hide the error.

## 3. Removed amounts above 3,000 AZN as outliers

122 orders had an amount above 3,000 AZN. The next highest amount is 2,855 AZN,
and the extreme values are about 500 times a normal sale. This points to a data
entry error. I removed them instead of keeping them because they would add
about 2.84 million AZN and distort the city and month ranking. Values up to
2,855 AZN were kept as valid high sales.

## 4. Kept the first duplicate and dropped the rest

There were 394 duplicate order rows and 29 duplicate customer rows. The
duplicates had the same IDs and the same values, so keeping the first row loses
no information. I did not aggregate duplicates because summing two copies would
double the revenue. Removing duplicate customer IDs also made
`validate="many_to_one"` pass.

## 5. Dropped 825 orders without a customer instead of inventing a city

The merge found 825 orders with a `customer_id` that is not in the customer
table. I dropped them from the final table because the city is required for the
city x month revenue. Assigning them to an `Unknown` city would keep the row
count higher but would not answer the city question correctly. The 825 rows are
recorded in the cleaning log.
