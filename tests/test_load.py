import pandas as pd
from etl.load import build_upsert_sql, load_to_postgres


def test_build_upsert_sql_generates_on_conflict_update():
    sql = build_upsert_sql("orders", ["row_id", "order_id", "sales"], conflict_col="row_id")
    assert "INSERT INTO orders (row_id, order_id, sales)" in sql
    assert "ON CONFLICT (row_id) DO UPDATE SET" in sql
    assert "order_id = EXCLUDED.order_id" in sql
    assert "sales = EXCLUDED.sales" in sql
    assert "row_id = EXCLUDED.row_id" not in sql


def test_load_to_postgres_empty_df_returns_zero():
    df = pd.DataFrame(columns=["row_id", "order_id"])
    assert load_to_postgres(df, "orders") == 0
