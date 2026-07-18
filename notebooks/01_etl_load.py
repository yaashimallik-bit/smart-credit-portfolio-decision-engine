"""
Wide-format CSV/XLS -> long-format relational schema -> MySQL.
Reads data/raw/default of credit card clients.xls and loads all 6 tables
in smart_credit_portfolio.
"""
import os

import pandas as pd
import pymysql
from dotenv import load_dotenv

load_dotenv()

RAW_PATH = r"C:\Users\yaash\OneDrive\ドキュメント\Smart-Credit-Portfolio-Decision-Engine\data\raw\default of credit card clients.xls"

DB_CONFIG = dict(
    host=os.environ["DB_HOST"],
    user=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    database=os.environ["DB_NAME"],
)

BILL_COLS = [f"BILL_AMT{i}" for i in range(1, 7)]
PAY_AMT_COLS = [f"PAY_AMT{i}" for i in range(1, 7)]
REPAY_COLS = ["PAY_0", "PAY_2", "PAY_3", "PAY_4", "PAY_5", "PAY_6"]  # month 1..6


def load_raw():
    df = pd.read_excel(RAW_PATH, header=1)
    df = df.rename(columns={"default payment next month": "default_next_month"})
    return df


def build_tables(df):
    customers = df[["ID", "SEX", "EDUCATION", "MARRIAGE", "AGE"]].rename(
        columns={"ID": "customer_id", "SEX": "gender", "EDUCATION": "education",
                 "MARRIAGE": "marital_status", "AGE": "age"}
    )

    credit_accounts = df[["ID", "LIMIT_BAL"]].rename(
        columns={"ID": "customer_id", "LIMIT_BAL": "credit_limit"}
    )

    billing = df.melt(id_vars="ID", value_vars=BILL_COLS,
                       var_name="col", value_name="bill_amount")
    billing["statement_month"] = billing["col"].str.replace("BILL_AMT", "").astype(int)
    billing = billing.rename(columns={"ID": "customer_id"})[
        ["customer_id", "statement_month", "bill_amount"]]

    payment = df.melt(id_vars="ID", value_vars=PAY_AMT_COLS,
                       var_name="col", value_name="payment_amount")
    payment["payment_month"] = payment["col"].str.replace("PAY_AMT", "").astype(int)
    payment = payment.rename(columns={"ID": "customer_id"})[
        ["customer_id", "payment_month", "payment_amount"]]

    month_map = {"PAY_0": 1, "PAY_2": 2, "PAY_3": 3, "PAY_4": 4, "PAY_5": 5, "PAY_6": 6}
    repayment = df.melt(id_vars="ID", value_vars=REPAY_COLS,
                         var_name="col", value_name="repayment_status")
    repayment["repayment_month"] = repayment["col"].map(month_map)
    repayment = repayment.rename(columns={"ID": "customer_id"})[
        ["customer_id", "repayment_month", "repayment_status"]]

    default_outcomes = df[["ID", "default_next_month"]].rename(
        columns={"ID": "customer_id"})

    return customers, credit_accounts, billing, payment, repayment, default_outcomes


def check_empty(cur, tables):
    for t in tables:
        cur.execute(f"SELECT COUNT(*) FROM {t}")
        count = cur.fetchone()[0]
        if count > 0:
            raise RuntimeError(f"{t} already has {count} rows — aborting to avoid duplicates. "
                                f"Truncate it first if you want to reload.")


def insert_df(cur, table, columns, df, batch_size=2000):
    placeholders = ", ".join(["%s"] * len(columns))
    col_list = ", ".join(columns)
    sql = f"INSERT INTO {table} ({col_list}) VALUES ({placeholders})"
    records = list(df[columns].itertuples(index=False, name=None))
    for i in range(0, len(records), batch_size):
        cur.executemany(sql, records[i:i + batch_size])
    return len(records)


def main():
    df = load_raw()
    customers, credit_accounts, billing, payment, repayment, default_outcomes = build_tables(df)

    conn = pymysql.connect(**DB_CONFIG)
    try:
        with conn.cursor() as cur:
            check_empty(cur, ["customers", "credit_accounts", "billing_history",
                               "payment_history", "repayment_history", "default_outcomes"])

            n = insert_df(cur, "customers",
                           ["customer_id", "gender", "education", "marital_status", "age"],
                           customers)
            print(f"customers: {n} rows")

            n = insert_df(cur, "credit_accounts", ["customer_id", "credit_limit"], credit_accounts)
            print(f"credit_accounts: {n} rows")

            n = insert_df(cur, "billing_history",
                           ["customer_id", "statement_month", "bill_amount"], billing)
            print(f"billing_history: {n} rows")

            n = insert_df(cur, "payment_history",
                           ["customer_id", "payment_month", "payment_amount"], payment)
            print(f"payment_history: {n} rows")

            n = insert_df(cur, "repayment_history",
                           ["customer_id", "repayment_month", "repayment_status"], repayment)
            print(f"repayment_history: {n} rows")

            n = insert_df(cur, "default_outcomes",
                           ["customer_id", "default_next_month"], default_outcomes)
            print(f"default_outcomes: {n} rows")

        conn.commit()
        print("Committed.")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()
