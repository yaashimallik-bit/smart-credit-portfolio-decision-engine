-- ============================================================
-- Executive Risk Report
-- smart_credit_portfolio
--
-- Framing: Monday morning briefing for the Head of Risk.
-- Every query below answers a business question first;
-- the SQL is just the translation.
-- ============================================================

USE smart_credit_portfolio;


-- ============================================================
-- SECTION 1: PORTFOLIO OVERVIEW
-- How big is the portfolio, and how exposed is the bank?
-- ============================================================

-- How many customers do we have on book?
SELECT COUNT(*) AS total_customers
FROM customers;


-- Total credit exposure: the maximum the bank could lose
-- across the entire portfolio if every customer maxed out and defaulted.
SELECT SUM(credit_limit) AS total_credit_exposure
FROM credit_accounts;


-- Average credit limit per customer
SELECT AVG(credit_limit) AS average_credit_limit
FROM credit_accounts;


-- Median credit limit
-- MySQL has no built-in MEDIAN() — use ROW_NUMBER() to find the
-- middle row(s) and average them (handles both odd and even counts).
WITH ranked_limits AS (
    SELECT
        credit_limit,
        ROW_NUMBER() OVER (ORDER BY credit_limit) AS row_num,
        COUNT(*) OVER () AS total_rows
    FROM credit_accounts
)
SELECT AVG(credit_limit) AS median_credit_limit
FROM ranked_limits
WHERE row_num IN (FLOOR((total_rows + 1) / 2), CEIL((total_rows + 1) / 2));


-- Portfolio default rate: what share of customers defaulted next month?
SELECT
    ROUND(AVG(default_next_month) * 100, 2) AS default_rate_pct
FROM default_outcomes;


-- ============================================================
-- SECTION 2: CUSTOMER DEMOGRAPHICS
-- Which customer segments make up the portfolio, and are they
-- inherently riskier?
-- ============================================================

-- Average age of the customer base
SELECT AVG(age) AS average_age
FROM customers;


-- Youngest customer
SELECT customer_id, age
FROM customers
ORDER BY age ASC
LIMIT 1;


-- Oldest customer
SELECT customer_id, age
FROM customers
ORDER BY age DESC
LIMIT 1;


-- Customers by education level: headcount and average credit limit
-- education: 1 = graduate school, 2 = university, 3 = high school, 4 = others
-- The raw data also contains undocumented codes 0, 5, 6 (14 + 280 + 51 = 345
-- customers) — grouped into 'Other/unknown' here rather than dropped, since
-- silently excluding them would understate the portfolio.
SELECT
    CASE c.education
        WHEN 1 THEN 'Graduate school'
        WHEN 2 THEN 'University'
        WHEN 3 THEN 'High school'
        ELSE 'Other/unknown'
    END AS education_level,
    COUNT(*) AS number_of_customers,
    ROUND(AVG(ca.credit_limit), 2) AS average_credit_limit
FROM customers c
JOIN credit_accounts ca ON ca.customer_id = c.customer_id
GROUP BY education_level
ORDER BY average_credit_limit DESC;


-- Customers by marital status: headcount and average credit limit
-- marital_status: 1 = married, 2 = single, 3 = other
-- Raw code 0 (54 customers) is undocumented — folded into 'Other' below.
SELECT
    CASE c.marital_status
        WHEN 1 THEN 'Married'
        WHEN 2 THEN 'Single'
        ELSE 'Other'
    END AS marital_status_label,
    COUNT(*) AS number_of_customers,
    ROUND(AVG(ca.credit_limit), 2) AS average_credit_limit
FROM customers c
JOIN credit_accounts ca ON ca.customer_id = c.customer_id
GROUP BY marital_status_label
ORDER BY average_credit_limit DESC;


-- Customers by gender: headcount, average credit limit, default rate
-- gender: 1 = male, 2 = female
SELECT
    CASE c.gender
        WHEN 1 THEN 'Male'
        WHEN 2 THEN 'Female'
    END AS gender_label,
    COUNT(*) AS number_of_customers,
    ROUND(AVG(ca.credit_limit), 2) AS average_credit_limit,
    ROUND(AVG(d.default_next_month) * 100, 2) AS default_rate_pct
FROM customers c
JOIN credit_accounts ca ON ca.customer_id = c.customer_id
JOIN default_outcomes d ON d.customer_id = c.customer_id
GROUP BY c.gender
ORDER BY default_rate_pct DESC;


-- ============================================================
-- SECTION 3: RISK DISTRIBUTION
-- How is repayment behaviour and monthly financial activity
-- distributed across the portfolio?
-- ============================================================

-- How many customer-months fall into each repayment status?
-- repayment_status: -2/-1/0 = no delay (paid duly / no consumption / revolving credit),
-- 1-9 = number of months payment has been delayed
SELECT
    repayment_status,
    COUNT(*) AS number_of_records
FROM repayment_history
GROUP BY repayment_status
ORDER BY number_of_records DESC;


-- Which single repayment status appears most often across the portfolio?
SELECT
    repayment_status,
    COUNT(*) AS number_of_records
FROM repayment_history
GROUP BY repayment_status
ORDER BY number_of_records DESC
LIMIT 1;


-- Average bill amount by month
-- statement_month: 1 = most recent (September), 6 = oldest (April)
SELECT
    statement_month,
    ROUND(AVG(bill_amount), 2) AS average_bill_amount
FROM billing_history
GROUP BY statement_month
ORDER BY statement_month;


-- Average payment amount by month
SELECT
    payment_month,
    ROUND(AVG(payment_amount), 2) AS average_payment_amount
FROM payment_history
GROUP BY payment_month
ORDER BY payment_month;


-- Which month carried the highest average bill?
SELECT
    statement_month,
    ROUND(AVG(bill_amount), 2) AS average_bill_amount
FROM billing_history
GROUP BY statement_month
ORDER BY average_bill_amount DESC
LIMIT 1;


-- ============================================================
-- SECTION 4: EXPOSURE
-- Where is the bank's money concentrated? These are the
-- customers a risk team would watch most closely.
-- ============================================================

-- Top 20 customers by credit limit — largest single-customer exposure
SELECT
    customer_id,
    credit_limit
FROM credit_accounts
ORDER BY credit_limit DESC
LIMIT 20;


-- Top 20 customers by total billed amount across all 6 months
-- (total exposure through spending, not just the assigned limit)
SELECT
    customer_id,
    SUM(bill_amount) AS total_bill_amount
FROM billing_history
GROUP BY customer_id
ORDER BY total_bill_amount DESC
LIMIT 20;


-- Top 20 customers by total amount paid across all 6 months
-- (the bank's best-behaved high-value customers)
SELECT
    customer_id,
    SUM(payment_amount) AS total_payment_amount
FROM payment_history
GROUP BY customer_id
ORDER BY total_payment_amount DESC
LIMIT 20;


-- ============================================================
-- SECTION 5: DEFAULT ANALYSIS
-- The core risk questions — what actually predicts default?
-- ============================================================

-- Do older customers default more?
SELECT
    CASE
        WHEN c.age < 30 THEN 'Under 30'
        WHEN c.age BETWEEN 30 AND 39 THEN '30-39'
        WHEN c.age BETWEEN 40 AND 49 THEN '40-49'
        WHEN c.age BETWEEN 50 AND 59 THEN '50-59'
        ELSE '60+'
    END AS age_group,
    COUNT(*) AS number_of_customers,
    ROUND(AVG(d.default_next_month) * 100, 2) AS default_rate_pct
FROM customers c
JOIN default_outcomes d ON d.customer_id = c.customer_id
GROUP BY age_group
ORDER BY default_rate_pct DESC;


-- Does education level affect default rate?
SELECT
    CASE c.education
        WHEN 1 THEN 'Graduate school'
        WHEN 2 THEN 'University'
        WHEN 3 THEN 'High school'
        ELSE 'Other/unknown'
    END AS education_level,
    COUNT(*) AS number_of_customers,
    ROUND(AVG(d.default_next_month) * 100, 2) AS default_rate_pct
FROM customers c
JOIN default_outcomes d ON d.customer_id = c.customer_id
GROUP BY education_level
ORDER BY default_rate_pct DESC;


-- Does marital status matter?
SELECT
    CASE c.marital_status
        WHEN 1 THEN 'Married'
        WHEN 2 THEN 'Single'
        ELSE 'Other'
    END AS marital_status_label,
    COUNT(*) AS number_of_customers,
    ROUND(AVG(d.default_next_month) * 100, 2) AS default_rate_pct
FROM customers c
JOIN default_outcomes d ON d.customer_id = c.customer_id
GROUP BY marital_status_label
ORDER BY default_rate_pct DESC;


-- Do higher credit limits mean higher or lower default risk?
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


-- Which repayment status is associated with the highest default rate?
-- Uses only repayment_month = 1 (the most recent status, PAY_0 / September)
-- since that is the status that directly precedes "default next month" —
-- using all 6 months would count each customer up to 6 times and blur
-- the causal link between "most recent behaviour" and "next month's outcome".
SELECT
    rh.repayment_status,
    COUNT(*) AS number_of_customers,
    ROUND(AVG(d.default_next_month) * 100, 2) AS default_rate_pct
FROM repayment_history rh
JOIN default_outcomes d ON d.customer_id = rh.customer_id
WHERE rh.repayment_month = 1
GROUP BY rh.repayment_status
ORDER BY default_rate_pct DESC;
