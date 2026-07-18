USE smart_credit_portfolio;

CREATE TABLE customers (
    customer_id INT PRIMARY KEY,
    gender TINYINT NOT NULL,
    education TINYINT NOT NULL,
    marital_status TINYINT NOT NULL,
    age TINYINT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE credit_accounts (
    account_id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    credit_limit DECIMAL(12,2) NOT NULL,
    FOREIGN KEY (customer_id)
        REFERENCES customers(customer_id)
);

CREATE TABLE billing_history (
    bill_id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    statement_month TINYINT NOT NULL,
    bill_amount DECIMAL(12,2),
    FOREIGN KEY (customer_id)
        REFERENCES customers(customer_id)
);

CREATE TABLE payment_history (
    payment_id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    payment_month TINYINT NOT NULL,
    payment_amount DECIMAL(12,2),
    FOREIGN KEY (customer_id)
        REFERENCES customers(customer_id)
);

CREATE TABLE repayment_history (
    repayment_id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    repayment_month TINYINT NOT NULL,
    repayment_status TINYINT,
    FOREIGN KEY (customer_id)
        REFERENCES customers(customer_id)
);

CREATE TABLE default_outcomes (
    customer_id INT PRIMARY KEY,
    default_next_month BOOLEAN,
    FOREIGN KEY (customer_id)
        REFERENCES customers(customer_id)
);
