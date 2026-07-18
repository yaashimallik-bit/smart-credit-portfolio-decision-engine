# Smart Credit Portfolio Decision Engine

An end-to-end credit risk system built on a real 30,000-customer credit card portfolio: a normalized SQL data warehouse, an executive risk report, 15 engineered risk features, a predictive model comparison, and a decision engine that turns a probability into a recommended action — wrapped in a 4-page Streamlit dashboard.

This is not a "load CSV → fit model → report accuracy" project. The point of building it this way was to go through the same steps a bank's analytics team actually would: normalize the data before touching it, validate before analyzing, audit for leakage before modeling, and translate a model's output into something a risk team could act on Monday morning.

## The business problem

A credit card issuer only finds out a customer is going to default after it's too late to do anything cheap about it. The earlier a bank can flag a customer drifting toward default, the more options it has — a lower limit, a payment reminder, a manual review — before the account becomes a loss instead of a working relationship.

This project treats that as a data problem: given 6 months of billing, payment, and repayment history for 30,000 cardholders, (1) identify who's likely to default next month, (2) understand what behavior actually predicts it, (3) quantify how much of the portfolio is at risk, and (4) turn that into concrete, tiered actions.

Full writeup: [docs/business_problem.md](docs/business_problem.md)

## Architecture

<img src="images/architecture_diagram.png" width="500">

Data flows one direction, and every stage is a checkpoint, not just a pipe: the ETL step is validated before analysis touches it, the SQL layer is validated before features are engineered on top of it, and every feature is audited for leakage before it's allowed near a model.

## Project structure

```
Smart-Credit-Portfolio-Decision-Engine/
├── data/
│   ├── raw/              UCI dataset, untouched
│   └── processed/        working copy + all dashboard/model export artifacts
├── docs/                 data dictionary, schema design, business problem writeups
├── sql/                  database creation, validation, executive report, feature SQL
├── notebooks/            ETL, EDA, feature engineering, modeling (Jupyter)
├── dashboard/            Streamlit executive dashboard (4 pages)
└── images/               architecture + ER diagrams, dashboard screenshots
```

## Database design

The raw dataset is one flat table mixing four different kinds of information — demographics, account details, 6 months of financial history, and the outcome. Rather than load it as-is, it's normalized into 6 tables, with the wide `BILL_AMT1..6` / `PAY_AMT1..6` / `PAY_0,2..6` columns converted from wide to **long format** (one row per customer-month). That means adding a 7th month of data later is an `INSERT`, not a schema migration.

<img src="images/er_diagram.png" width="800">

```sql
-- sql/01_create_tables.sql (excerpt)
CREATE TABLE billing_history (
    bill_id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    statement_month TINYINT NOT NULL,
    bill_amount DECIMAL(12,2),
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);
```

Validated in [sql/01_data_validation.sql](sql/01_data_validation.sql): row counts match expected exactly, 0 duplicate customers, 0 orphaned foreign keys across all 5 child tables, 0 unexpected nulls.

## SQL analytics

[sql/02_executive_risk_report.sql](sql/02_executive_risk_report.sql) — 24 queries across 5 sections (portfolio overview, demographics, risk distribution, exposure, default analysis), written to answer business questions, not to demonstrate syntax:

```sql
-- Does credit limit relate to default risk?
SELECT
    CASE
        WHEN ca.credit_limit < 50000 THEN 'Under 50k'
        WHEN ca.credit_limit BETWEEN 50000 AND 99999 THEN '50k-99k'
        WHEN ca.credit_limit BETWEEN 100000 AND 199999 THEN '100k-199k'
        WHEN ca.credit_limit BETWEEN 200000 AND 499999 THEN '200k-499k'
        ELSE '500k+'
    END AS credit_limit_bucket,
    COUNT(*) AS number_of_customers,
    ROUND(AVG(d.default_next_month) * 100, 2) AS default_rate_pct
FROM credit_accounts ca
JOIN default_outcomes d ON d.customer_id = ca.customer_id
GROUP BY credit_limit_bucket
ORDER BY MIN(ca.credit_limit);
```
Result: default rate falls from **36.1%** (under 50k limit) to **11.2%** (500k+) — monotonic, and the strongest single demographic-adjacent signal found in this section.

Along the way, this surfaced a real data quality issue — `education` and `marital_status` contain undocumented codes (0, 5, 6) beyond the documented range — caught because a naive `GROUP BY` produced duplicate "Other" rows instead of one merged bucket. Fixed by grouping on the resolved label instead of the raw code.

## Feature engineering

[sql/03_customer_risk_profile.sql](sql/03_customer_risk_profile.sql) builds 13 of 15 features via SQL joins/aggregates; [notebooks/03_feature_engineering.ipynb](notebooks/03_feature_engineering.ipynb) adds the last 2 in Python (a regression slope and a coefficient of variation — not clean SQL aggregates). Full rationale: [docs/customer_risk_profile_schema.md](docs/customer_risk_profile_schema.md).

| Feature | What it measures |
|---|---|
| credit_utilization | Spending relative to credit limit |
| payment_ratio | Portion of billed amount actually repaid |
| outstanding_balance | Net unpaid debt across the window |
| max_delinquency / avg_delinquency / late_payment_count | Repayment behavior — turned out to be the dominant signal |
| bill_trend | Regression slope of monthly bills — is debt growing or shrinking |
| payment_consistency | Coefficient of variation of monthly payments |

Two things worth calling out because they weren't in the original plan:

- **A bug caught before it shipped**: `statement_month` in the source data runs *backwards* (1 = September, 6 = April). Computing `bill_trend` directly against that column would have silently inverted the feature's meaning. Caught and fixed before training, not after.
- **A counterintuitive, statistically confirmed finding**: non-defaulters have a *higher* average bill trend than defaulters (2,749.8 vs 2,216.1), the opposite of the initial hypothesis — confirmed significant with both Welch's t-test (p=8.01e-06) and Mann-Whitney U (p=4.56e-39). Healthy customers keep spending and paying; customers heading toward default more often plateau.

## Machine learning

[notebooks/04_predictive_risk_model.ipynb](notebooks/04_predictive_risk_model.ipynb) — feature-audited (leakage + fair-lending review) before training, 80/20 stratified split, `random_state=42`.

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---|---|---|---|---|
| Logistic Regression (baseline) | 0.739 | 0.436 | 0.613 | 0.509 | 0.747 |
| Decision Tree | 0.730 | 0.426 | 0.638 | 0.511 | 0.756 |
| XGBoost | 0.742 | 0.441 | 0.628 | 0.518 | 0.761 |
| **Random Forest (deployed)** | 0.748 | 0.449 | 0.619 | 0.520 | **0.770** |

**Why start with Logistic Regression**: banks favor interpretable models, and it turned out to matter here — it lands only 2.3 points of AUC behind the winning Random Forest. That's a legitimate, reportable finding: most of the predictive signal in this problem is captured by a linear model, and in a regulated context that's a real argument for shipping the simpler one instead of the marginally-better ensemble.

**Why Random Forest anyway**: it won on ROC-AUC and its predictions are also directly explainable via feature importance, which lines up with everything else in this project — `max_delinquency`, `late_payment_count`, and `avg_delinquency` dominate, outweighing every financial-amount feature combined.

**Honest limitation**: recall tops out around 0.61-0.64 across all four models — even the best model misses roughly 1 in 3 actual defaulters. Pushing recall higher means accepting more false positives; where that trade-off should sit is a business decision about the relative cost of each error, not a modeling one.

## Decision engine

Predicted probability gets translated into a tier and an action, validated out-of-sample before being trusted:

| Risk tier | Actual default rate (held-out) | Recommended action |
|---|---|---|
| Low | 7.2% | No action |
| Medium | 15.6% | Monitor |
| High | 34.2% | Manual review |
| Critical | 60.9% | Collections / no credit increase |

The monotonic climb on data the model never trained on is the whole point — it confirms the tiers mean what they claim to mean, not just that the model fits its own training set.

## Dashboard

4-page Streamlit dashboard, reading only from precomputed CSV exports (no live DB connection required to run it): portfolio overview (KPIs + composition), customer behavior (distributions + monthly trends), predictive analytics (ROC curves, confusion matrix, feature importance), and the decision engine (action table + an explicitly-labeled illustrative impact estimate).

<!--
Screenshots to add — dashboard is runnable locally (see below); grab these 4 tabs and save under images/ with these exact names:
  images/dashboard_portfolio_overview.png
  images/dashboard_customer_behavior.png
  images/dashboard_predictive_analytics.png
  images/dashboard_decision_engine.png
Then uncomment the block below.

### Portfolio overview
![Portfolio overview](images/dashboard_portfolio_overview.png)

### Customer behavior
![Customer behavior](images/dashboard_customer_behavior.png)

### Predictive analytics
![Predictive analytics](images/dashboard_predictive_analytics.png)

### Decision engine
![Decision engine](images/dashboard_decision_engine.png)
-->

Run it yourself:
```bash
streamlit run dashboard/app.py
```

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env   # then fill in your local MySQL credentials
```

Run `sql/00_create_database.sql` and `sql/01_create_tables.sql` against your MySQL instance, then `notebooks/01_etl_load.py` to populate it. Notebooks 02-04 and `dashboard/app.py` load credentials from `.env` via `python-dotenv` — nothing is hardcoded in the code.

## Tech stack

- **Database**: MySQL 8.0
- **ETL / analysis**: Python, pandas, numpy
- **Machine learning**: scikit-learn, XGBoost
- **Visualization**: matplotlib, seaborn, Plotly
- **Dashboard**: Streamlit

## Key results

- 22.12% portfolio default rate across 30,000 customers, ₹502.5 Cr total credit exposure
- Repayment behavior (delinquency), not spending or balance size, is the dominant predictor of default — consistent across the SQL analysis, the EDA, and every trained model's feature importance
- Random Forest: ROC-AUC 0.770; interpretable Logistic Regression baseline: 0.747
- Decision engine tiers validated out-of-sample: 7.2% → 15.6% → 34.2% → 60.9% actual default rate, Low to Critical

## Limitations

- Public academic dataset — no transaction-level detail, no income data, no merchant category information
- No causal measurement of intervention effectiveness (the "expected portfolio impact" figures on the dashboard are explicitly labeled as a scenario estimate, not a validated effect)
- `gender`, `age`, `education`, and `marital_status` are used as model features here for completeness, but any real deployment would need fair-lending / disparate-impact review before using them in an actual credit decision
- Recall (~0.61-0.64) means roughly 1 in 3 real defaulters are still missed at the current threshold

## Future work

- Threshold tuning against actual cost-of-error estimates instead of round-number cutoffs
- A/B test an actual intervention to replace the illustrative impact estimate with a measured one
- Fairness audit on the demographic features before any real deployment
