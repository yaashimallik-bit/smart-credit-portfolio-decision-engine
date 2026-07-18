# Schema Design

The raw dataset is a single flat table mixing four different kinds of information: customer demographics, account details, six months of financial history, and the default outcome. We're splitting it into a normalized relational schema instead of loading it as-is.

## Entities

**customers** — one row per person (demographics only)
- customer_id (PK), gender, age, education, marital_status

**credit_accounts** — one row per card (a customer could have more than one, even though this dataset only has one each)
- account_id (PK), customer_id (FK), credit_limit

**billing_history** — long format, 6 rows per customer instead of BILL_AMT1..6
- bill_id (PK), customer_id (FK), billing_month, bill_amount

**payment_history** — long format, 6 rows per customer instead of PAY_AMT1..6
- payment_id (PK), customer_id (FK), payment_month, payment_amount

**repayment_history** — long format, 6 rows per customer instead of PAY_0, PAY_2..6
- repayment_id (PK), customer_id (FK), month, repayment_status

**default_status** — the target label
- customer_id (PK, FK), default_next_month

## Relationships

```
customers (1) ──< credit_accounts
customers (1) ──< billing_history
customers (1) ──< payment_history
customers (1) ──< repayment_history
customers (1) ── default_status (1:1)
```

## Why long format instead of wide (BILL_AMT1..6)?

Wide format hardcodes the number of months into the schema. Adding a new month of data (e.g. January 2026) would require adding a new column (`BILL_AMT7`, `BILL_AMT8`, ...) — a schema migration every month. Long format just means inserting new rows, no schema changes, and it's what SQL aggregate functions (SUM, AVG, window functions over `billing_month`) are built for.

## Naming conventions

- `snake_case` for all tables and columns (`customer_id`, not `CustomerID`)
- Every table gets its own surrogate primary key where it makes sense (`bill_id`, `payment_id`, etc.), plus a foreign key back to `customer_id`
- Audit columns (`created_at`, `updated_at`) on every table, even though the source dataset doesn't provide them — mirrors how production tables are actually built
