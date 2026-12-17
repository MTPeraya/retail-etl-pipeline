from dataclasses import dataclass
from pathlib import Path
import numpy as np
import pandas as pd


REQUIRED_STRING_IDS = ("Order ID", "Product ID", "Customer ID")

FINAL_COLUMNS = [
    "row_id",
    "order_id",
    "order_date",
    "ship_date",
    "ship_mode",
    "customer_id",
    "customer_name",
    "segment",
    "country",
    "region",
    "state",
    "city",
    "product_id",
    "category",
    "sub_category",
    "sales",
    "profit",
    "quantity",
    "discount",
    "shipping_cost",
    "profit_margin",
    "ingested_at",
]

COLUMN_RENAME_MAP = {
    "Row ID": "row_id",
    "Order ID": "order_id",
    "Order Date": "order_date",
    "Ship Date": "ship_date",
    "Ship Mode": "ship_mode",
    "Customer ID": "customer_id",
    "Customer Name": "customer_name",
    "Segment": "segment",
    "Country": "country",
    "Region": "region",
    "State": "state",
    "City": "city",
    "Product ID": "product_id",
    "Category": "category",
    "Sub-Category": "sub_category",
    "Sales": "sales",
    "Profit": "profit",
    "Quantity": "quantity",
    "Discount": "discount",
    "Shipping Cost": "shipping_cost",
    "Profit Margin": "profit_margin",
    "Ingested At": "ingested_at",
}


@dataclass(frozen=True)
class TransformStats:
    """Summary counts from row-level validation and transformation."""

    total_rows: int
    valid_rows: int
    rejected_rows: int
    rejection_reasons: dict[str, int]


def _has_valid_string_id(series: pd.Series) -> pd.Series:
    return series.notna() & series.astype(str).str.strip().ne("")


def transform_data(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, TransformStats]:
    """Validate, clean, and enrich raw retail order rows.

    Returns a tuple of (valid_df, rejected_df, stats). Rejected rows include
    a ``rejection_reason`` column explaining why each row was quarantined.
    """
    if df.empty:
        empty_valid = pd.DataFrame(columns=FINAL_COLUMNS)
        empty_rejected = df.copy()
        empty_rejected["rejection_reason"] = pd.Series(dtype="object")
        stats = TransformStats(
            total_rows=0,
            valid_rows=0,
            rejected_rows=0,
            rejection_reasons={},
        )
        return empty_valid, empty_rejected, stats

    row_id_num = pd.to_numeric(df["Row ID"], errors="coerce")
    valid_row_id = row_id_num.notna() & (row_id_num % 1 == 0)

    valid_string_ids = pd.Series(True, index=df.index)
    for col in REQUIRED_STRING_IDS:
        valid_string_ids &= _has_valid_string_id(df[col])

    missing_id_mask = ~(valid_row_id & valid_string_ids)

    qty_num = pd.to_numeric(df["Quantity"], errors="coerce")
    invalid_qty_mask = ~(qty_num.notna() & (qty_num > 0))

    order_dates = pd.to_datetime(df["Order Date"], errors="coerce")
    ship_dates = pd.to_datetime(df["Ship Date"], errors="coerce")
    invalid_date_mask = ~(order_dates.notna() & ship_dates.notna())

    invalid_mask = missing_id_mask | invalid_qty_mask | invalid_date_mask

    reasons = pd.Series("", index=df.index, dtype="object")
    for mask, label in (
        (missing_id_mask, "missing_id"),
        (invalid_qty_mask, "invalid_quantity"),
        (invalid_date_mask, "invalid_date"),
    ):
        reasons = np.where(
            mask,
            np.where(reasons == "", label, reasons + "; " + label),
            reasons,
        )

    rejected_df = df.loc[invalid_mask].copy()
    rejected_df["rejection_reason"] = pd.Series(reasons, index=df.index).loc[invalid_mask]

    reason_counts = (
        rejected_df["rejection_reason"].value_counts().to_dict()
        if not rejected_df.empty
        else {}
    )
    reason_counts = {str(k): int(v) for k, v in reason_counts.items()}

    valid_df = df.loc[~invalid_mask].copy()
    valid_df["Row ID"] = row_id_num.loc[~invalid_mask].astype(int)
    valid_df["Quantity"] = qty_num.loc[~invalid_mask].astype(int)
    valid_df["Order Date"] = order_dates.loc[~invalid_mask]
    valid_df["Ship Date"] = ship_dates.loc[~invalid_mask]

    sales_num = pd.to_numeric(valid_df["Sales"], errors="coerce")
    profit_num = pd.to_numeric(valid_df["Profit"], errors="coerce")
    valid_df["Profit Margin"] = np.where(
        sales_num != 0,
        profit_num / sales_num,
        np.nan,
    )
    valid_df["Ingested At"] = pd.Timestamp.now()

    valid_df = valid_df.rename(columns=COLUMN_RENAME_MAP)[FINAL_COLUMNS]

    stats = TransformStats(
        total_rows=len(df),
        valid_rows=len(valid_df),
        rejected_rows=len(rejected_df),
        rejection_reasons=reason_counts,
    )
    return valid_df, rejected_df, stats


def write_quarantine(
    rejected_df: pd.DataFrame,
    output_path: str | Path = "data/quarantine/rejected_orders.csv",
) -> Path | None:
    """Write rejected rows to a quarantine CSV file if any exist."""
    if rejected_df.empty:
        return None
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    rejected_df.to_csv(path, index=False)
    return path
