import os
import pandas as pd
import psycopg2
from psycopg2.extras import execute_values

DEFAULT_DB_URL = "postgresql://postgres:postgres@postgres:5432/postgres"


def build_upsert_sql(
    table_name: str,
    columns: list[str],
    conflict_col: str = "row_id",
) -> str:
    """Build a PostgreSQL ON CONFLICT DO UPDATE statement."""
    col_list = ", ".join(columns)
    update_cols = [col for col in columns if col != conflict_col]
    updates = ", ".join(f"{col} = EXCLUDED.{col}" for col in update_cols)
    return (
        f"INSERT INTO {table_name} ({col_list}) VALUES %s "
        f"ON CONFLICT ({conflict_col}) DO UPDATE SET {updates}"
    )


def load_to_postgres(
    df: pd.DataFrame,
    table_name: str = "orders",
    db_url: str | None = None,
    batch_size: int = 1000,
) -> int:
    """Idempotently upsert a DataFrame into PostgreSQL using row_id."""
    if df.empty:
        return 0

    conn_url = db_url or os.getenv("DATABASE_URL", DEFAULT_DB_URL)
    columns = list(df.columns)
    upsert_sql = build_upsert_sql(table_name, columns, conflict_col="row_id")

    prepared = df.astype(object).where(pd.notna(df), None)
    rows = [
        tuple(v.to_pydatetime() if hasattr(v, "to_pydatetime") else v for v in row)
        for row in prepared.itertuples(index=False, name=None)
    ]

    with psycopg2.connect(conn_url) as conn:
        with conn.cursor() as cur:
            for start in range(0, len(rows), batch_size):
                execute_values(cur, upsert_sql, rows[start : start + batch_size])

    return len(rows)
