# customer_risk_profile — schema design

One row per customer (30,000 rows). Built by joining and aggregating the six normalized tables. This is the dataset the ML model will actually train on — not the raw wide CSV.

## Columns

| Column | Type | Source | Why it's here |
|---|---|---|---|
| customer_id | INT (PK) | customers | Join key |
| age | TINYINT | customers | Baseline demographic segmentation |
| gender | TINYINT | customers | Baseline demographic segmentation |
| education | TINYINT | customers | Baseline demographic segmentation |
| marital_status | TINYINT | customers | Baseline demographic segmentation |
| credit_limit | DECIMAL(12,2) | credit_accounts | Needed as the denominator for utilization |
| avg_monthly_bill | DECIMAL(12,2) | billing_history | Typical spending level |
| avg_monthly_payment | DECIMAL(12,2) | payment_history | Typical repayment capacity |
| credit_utilization | DECIMAL(8,4) | avg_monthly_bill / credit_limit | How much of their available credit they're actually using — high utilization is a classic stress signal |
| payment_ratio | DECIMAL(8,4) | SUM(payment_amount) / SUM(bill_amount) | What fraction of what they owe they actually pay — the "do they pay their bills" feature |
| outstanding_balance | DECIMAL(12,2) | SUM(bill_amount) − SUM(payment_amount) | Net unpaid debt across the 6-month window |
| max_delinquency | TINYINT | MAX(repayment_status) | Worst single late-payment event — a one-time 4-month delay is a different risk profile than never-late |
| avg_delinquency | DECIMAL(6,3) | AVG(repayment_status) | Overall repayment behaviour trend, smoothed across 6 months |
| late_payment_count | TINYINT | COUNT(repayment_status > 0) | How often, not just how badly, they've been late |
| bill_trend | DECIMAL(10,2) | slope of bill_amount over statement_month | Is their debt growing or shrinking month over month |
| payment_consistency | DECIMAL(8,4) | coefficient of variation of payment_amount (stddev / mean) | Distinguishes a customer who pays ~20k every month from one who swings between 0 and 80k — the second is harder to predict even if their average is the same |
| default_next_month | TINYINT | default_outcomes | **Target label — not a feature.** Carried along for training/validation, must be excluded from the model's input feature set to avoid leakage |

## Division of labor (matches the SQL/Python split you specified)

**SQL builds columns 1–13** (everything through `late_payment_count`) — these are all straightforward joins and `GROUP BY` aggregates across the normalized tables. This becomes `sql/03_customer_risk_profile.sql`.

**Python adds columns 14–15** (`bill_trend`, `payment_consistency`) — trend requires a regression slope across the 6 monthly points per customer, and consistency is a derived statistic; both are naturally vectorized in pandas/numpy rather than hand-rolled in SQL. This becomes a notebook step that reads the SQL output and appends these two columns before the dataset is considered final.

That's 10 engineered features (avg_monthly_bill through payment_consistency) plus 4 demographic passthroughs plus the target — 15 columns total, matching today's "10–15 engineered features" target.

## Note on repayment_status month choice

Bill/payment aggregates use all 6 months (that's the point — spending and repayment *pattern*). But `max_delinquency`, `avg_delinquency`, and `late_payment_count` will also use all 6 months here, since "have they been late multiple times" is inherently about the whole window, not just the most recent month (unlike the single-month default-rate query from the executive report, which deliberately isolated month 1 to avoid diluting the causal link to `default_next_month`).
