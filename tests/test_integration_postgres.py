import os
from pathlib import Path
import pandas as pd
import psycopg2
import pytest

from etl.load import load_to_postgres
from etl.transform import transform_data

DATABASE_URL = os.getenv("DATABASE_URL")


def _sample_raw_df(sales_row1: float = 100.0, qty_row1: int = 3) -> pd.DataFrame:
    return pd.DataFrame([
        {
            "Row ID": 1,
            "Order ID": "CA-2011-130813",
            "Order Date": "2011-01-07 00:00:00.000",
            "Ship Date": "2011-01-09 00:00:00.000",
            "Ship Mode": "Second Class",
            "Customer ID": "LS-172304",
            "Customer Name": "Lycoris Saunders",
            "Segment": "Consumer",
            "Country": "United States",
            "Region": "West",
            "State": "California",
            "City": "Los Angeles",
            "Product ID": "OFF-PA-10002005",
            "Category": "Office Supplies",
            "Sub-Category": "Paper",
            "Sales": sales_row1,
            "Profit": 25.0,
            "Quantity": qty_row1,
            "Discount": 0.0,
            "Shipping Cost": 4.37,
        },
        {
            "Row ID": 2,
            "Order ID": "CA-2011-148614",
            "Order Date": "2011-01-21 00:00:00.000",
            "Ship Date": "2011-01-26 00:00:00.000",
            "Ship Mode": "Standard Class",
            "Customer ID": "MV-174854",
            "Customer Name": "Mark Van Huff",
            "Segment": "Consumer",
            "Country": "United States",
            "Region": "West",
            "State": "California",
            "City": "Los Angeles",
            "Product ID": "OFF-PA-10002893",
            "Category": "Office Supplies",
            "Sub-Category": "Paper",
            "Sales": 50.0,
            "Profit": 10.0,
            "Quantity": 2,
            "Discount": 0.0,
            "Shipping Cost": 0.94,
        },
    ])


@pytest.mark.skipif(not DATABASE_URL, reason="DATABASE_URL not set")
def test_idempotent_upsert_updates_in_place_without_duplicates():
    schema_sql = Path("sql/schema.sql").read_text()

    with psycopg2.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute(schema_sql)
            cur.execute("TRUNCATE TABLE orders")

    df_first, _, _ = transform_data(_sample_raw_df(sales_row1=100.0, qty_row1=3))
    first_loaded = load_to_postgres(df_first, "orders", db_url=DATABASE_URL)
    assert first_loaded == 2

    df_second, _, _ = transform_data(_sample_raw_df(sales_row1=250.0, qty_row1=7))
    second_loaded = load_to_postgres(df_second, "orders", db_url=DATABASE_URL)
    assert second_loaded == 2

    with psycopg2.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM orders")
            assert cur.fetchone()[0] == 2

            cur.execute("SELECT sales, quantity FROM orders WHERE row_id = 1")
            sales, quantity = cur.fetchone()
            assert float(sales) == 250.0
            assert quantity == 7

            with pytest.raises(psycopg2.IntegrityError):
                cur.execute(
                    "INSERT INTO orders (row_id, order_id, order_date, ship_date, customer_id, product_id, quantity) "
                    "VALUES (999, 'ORD-1', '2020-01-01', '2020-01-02', 'CUST-1', 'PROD-1', -1)"
                )
            conn.rollback()
