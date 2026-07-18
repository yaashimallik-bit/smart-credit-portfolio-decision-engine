-- ============================================================
-- customer_risk_profile
--
-- One row per customer. Joins + aggregates the 6 normalized
-- tables into the analytical dataset the ML model will train on.
-- Columns 1-13 (through late_payment_count) are built here in SQL.
-- bill_trend and payment_consistency are added later in Python
-- (Phase 3) since they need a regression slope / coefficient of
-- variation across the 6 monthly points per customer.
-- ============================================================

USE smart_credit_portfolio;

DROP TABLE IF EXISTS customer_risk_profile;

CREATE TABLE customer_risk_profile (
    customer_id           INT PRIMARY KEY,
    age                   TINYINT,
    gender                TINYINT,
    education             TINYINT,
    marital_status        TINYINT,
    credit_limit          DECIMAL(12,2),
    avg_monthly_bill      DECIMAL(12,2),
    avg_monthly_payment   DECIMAL(12,2),
    credit_utilization    DECIMAL(8,4),
    payment_ratio         DECIMAL(8,4),
    outstanding_balance   DECIMAL(12,2),
    max_delinquency       TINYINT,
    avg_delinquency       DECIMAL(6,3),
    late_payment_count    TINYINT,
    bill_trend            DECIMAL(10,2) NULL,
    payment_consistency   DECIMAL(8,4) NULL,
    default_next_month    TINYINT,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

INSERT INTO customer_risk_profile (
    customer_id, age, gender, education, marital_status, credit_limit,
    avg_monthly_bill, avg_monthly_payment, credit_utilization, payment_ratio,
    outstanding_balance, max_delinquency, avg_delinquency, late_payment_count,
    default_next_month
)
WITH billing_agg AS (
    SELECT
        customer_id,
        AVG(bill_amount) AS avg_monthly_bill,
        SUM(bill_amount) AS total_bill_amount
    FROM billing_history
    GROUP BY customer_id
),
payment_agg AS (
    SELECT
        customer_id,
        AVG(payment_amount) AS avg_monthly_payment,
        SUM(payment_amount) AS total_payment_amount
    FROM payment_history
    GROUP BY customer_id
),
repayment_agg AS (
    SELECT
        customer_id,
        MAX(repayment_status) AS max_delinquency,
        AVG(repayment_status) AS avg_delinquency,
        SUM(CASE WHEN repayment_status > 0 THEN 1 ELSE 0 END) AS late_payment_count
    FROM repayment_history
    GROUP BY customer_id
)
SELECT
    c.customer_id,
    c.age,
    c.gender,
    c.education,
    c.marital_status,
    ca.credit_limit,
    ba.avg_monthly_bill,
    pa.avg_monthly_payment,
    -- utilization guarded against a zero credit limit (shouldn't happen — validated NOT NULL/no zeros earlier — but safe regardless)
    ba.avg_monthly_bill / NULLIF(ca.credit_limit, 0) AS credit_utilization,
    -- payment ratio guarded against customers with zero total billed amount across all 6 months
    pa.total_payment_amount / NULLIF(ba.total_bill_amount, 0) AS payment_ratio,
    ba.total_bill_amount - pa.total_payment_amount AS outstanding_balance,
    ra.max_delinquency,
    ra.avg_delinquency,
    ra.late_payment_count,
    d.default_next_month
FROM customers c
JOIN credit_accounts ca ON ca.customer_id = c.customer_id
JOIN billing_agg ba ON ba.customer_id = c.customer_id
JOIN payment_agg pa ON pa.customer_id = c.customer_id
JOIN repayment_agg ra ON ra.customer_id = c.customer_id
JOIN default_outcomes d ON d.customer_id = c.customer_id;
