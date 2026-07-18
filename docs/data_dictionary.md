# Data Dictionary

Source: `data/raw/default of credit card clients.xls` (UCI "Default of Credit Card Clients", 30,000 rows)

Target variable: `default payment next month` (1 = defaulted next month, 0 = did not default)

| Column | Description | Business Meaning |
|---|---|---|
| ID | Customer ID | Unique identifier for each credit card account |
| LIMIT_BAL | Credit limit (NT dollar) | Maximum amount the bank is willing to lend this customer, including individual and family/supplementary credit |
| SEX | Gender (1 = male, 2 = female) | Demographic segmentation field |
| EDUCATION | Education level (1 = graduate school, 2 = university, 3 = high school, 4 = others) | Proxy for income stability and financial literacy |
| MARRIAGE | Marital status (1 = married, 2 = single, 3 = others) | Demographic segmentation field |
| AGE | Age in years | Used for customer segmentation and risk profiling |
| PAY_0 | Repayment status, September | -1 = paid duly, 1 = payment delay 1 month, 2 = delay 2 months, ... 9 = delay 9+ months |
| PAY_2 | Repayment status, August | Same coding as PAY_0 |
| PAY_3 | Repayment status, July | Same coding as PAY_0 |
| PAY_4 | Repayment status, June | Same coding as PAY_0 |
| PAY_5 | Repayment status, May | Same coding as PAY_0 |
| PAY_6 | Repayment status, April | Same coding as PAY_0 |
| BILL_AMT1 | September statement balance | What the customer owed that month — reflects spending behaviour |
| BILL_AMT2 | August statement balance | What the customer owed that month |
| BILL_AMT3 | July statement balance | What the customer owed that month |
| BILL_AMT4 | June statement balance | What the customer owed that month |
| BILL_AMT5 | May statement balance | What the customer owed that month |
| BILL_AMT6 | April statement balance | What the customer owed that month |
| PAY_AMT1 | September payment | Amount actually paid that month — reflects repayment behaviour |
| PAY_AMT2 | August payment | Amount actually paid that month |
| PAY_AMT3 | July payment | Amount actually paid that month |
| PAY_AMT4 | June payment | Amount actually paid that month |
| PAY_AMT5 | May payment | Amount actually paid that month |
| PAY_AMT6 | April payment | Amount actually paid that month |
| default payment next month | Target label | 1 = customer defaulted the following month, 0 = customer did not default |

_Note: not every column has a fully verified description yet — fill in the remaining nuances (e.g. exact PAY_x edge case codes like 0 and -2) as we explore the data in SQL._
