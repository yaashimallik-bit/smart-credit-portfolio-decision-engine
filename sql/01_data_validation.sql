USE smart_credit_portfolio;

-- 1. Row counts
SELECT 'customers' AS table_name, COUNT(*) AS row_count FROM customers
UNION ALL SELECT 'credit_accounts', COUNT(*) FROM credit_accounts
UNION ALL SELECT 'billing_history', COUNT(*) FROM billing_history
UNION ALL SELECT 'payment_history', COUNT(*) FROM payment_history
UNION ALL SELECT 'repayment_history', COUNT(*) FROM repayment_history
UNION ALL SELECT 'default_outcomes', COUNT(*) FROM default_outcomes;

-- 2. Duplicate customers
SELECT customer_id, COUNT(*)
FROM customers
GROUP BY customer_id
HAVING COUNT(*) > 1;

-- 3. Missing credit limits
SELECT *
FROM credit_accounts
WHERE credit_limit IS NULL;

-- 4. Orphan records — billing_history rows with no matching customer
SELECT *
FROM billing_history bh
LEFT JOIN customers c
    ON bh.customer_id = c.customer_id
WHERE c.customer_id IS NULL;

-- 4b. Orphan records — same check across the other child tables
SELECT *
FROM payment_history ph
LEFT JOIN customers c ON ph.customer_id = c.customer_id
WHERE c.customer_id IS NULL;

SELECT *
FROM repayment_history rh
LEFT JOIN customers c ON rh.customer_id = c.customer_id
WHERE c.customer_id IS NULL;

SELECT *
FROM credit_accounts ca
LEFT JOIN customers c ON ca.customer_id = c.customer_id
WHERE c.customer_id IS NULL;

SELECT *
FROM default_outcomes d
LEFT JOIN customers c ON d.customer_id = c.customer_id
WHERE c.customer_id IS NULL;
