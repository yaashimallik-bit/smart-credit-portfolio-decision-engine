# Business Problem

Credit card issuers extend a line of credit on the assumption that most customers will repay what they borrow. When a customer defaults, the bank absorbs the loss directly, so the earlier a bank can flag a customer who is drifting toward default, the more options it has to intervene — lowering a credit limit, adjusting payment terms, or reaching out before the account becomes unrecoverable.

This project treats that challenge as a data problem. Using six months of repayment history, billing, and payment data for 30,000 cardholders, the goal is to:

1. Identify which customers are likely to default next month, before it happens.
2. Understand the behavioural patterns (missed payments, rising balances, shrinking repayments) that precede a default.
3. Quantify how much of the overall credit portfolio is at risk.
4. Turn those findings into concrete actions — who to flag, who to reward, and where the bank should tighten or loosen credit — that reduce losses without alienating good customers.

The dataset is treated as a stand-in for a real banking system: rather than analyzing it as a single flat table, it will first be redesigned into a proper relational schema, then queried and modeled the way an analytics or risk team actually would.
