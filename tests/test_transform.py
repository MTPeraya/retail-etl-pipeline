import math
from pathlib import Path
import pandas as pd

from etl.transform import TransformStats, transform_data, write_quarantine


def _base_row(**overrides) -> dict:
    row = {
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
        "Sales": 100.0,
        "Profit": 25.0,
        "Quantity": 3,
        "Discount": 0.0,
        "Shipping Cost": 4.37,
    }
    row.update(overrides)
    return row


def test_transform_valid_row_preserves_row_id_and_computes_margin():
    df = pd.DataFrame([_base_row()])
    cleaned, rejected, stats = transform_data(df)

    assert stats == TransformStats(
        total_rows=1,
        valid_rows=1,
        rejected_rows=0,
        rejection_reasons={},
    )
    assert rejected.empty
    assert len(cleaned) == 1
    assert cleaned.iloc[0]["row_id"] == 1
    assert cleaned.iloc[0]["profit_margin"] == 0.25


def test_transform_rejects_missing_and_blank_ids_with_reason():
    df = pd.DataFrame([
        _base_row(**{"Row ID": 1, "Order ID": None}),
        _base_row(**{"Row ID": 2, "Product ID": "   "}),
        _base_row(**{"Row ID": 3, "Customer ID": ""}),
        _base_row(**{"Row ID": None}),
        _base_row(**{"Row ID": "not-an-int"}),
        _base_row(**{"Row ID": 6}),
    ])
    cleaned, rejected, stats = transform_data(df)

    assert stats.total_rows == 6
    assert stats.valid_rows == 1
    assert stats.rejected_rows == 5
    assert stats.rejection_reasons == {"missing_id": 5}
    assert list(cleaned["row_id"]) == [6]
    assert list(rejected["rejection_reason"]) == ["missing_id"] * 5


def test_transform_rejects_non_positive_or_invalid_quantity_with_reason():
    df = pd.DataFrame([
        _base_row(**{"Row ID": 1, "Quantity": -2}),
        _base_row(**{"Row ID": 2, "Quantity": 0}),
        _base_row(**{"Row ID": 3, "Quantity": "bad"}),
        _base_row(**{"Row ID": 4, "Quantity": 5}),
    ])
    cleaned, rejected, stats = transform_data(df)

    assert stats.total_rows == 4
    assert stats.valid_rows == 1
    assert stats.rejected_rows == 3
    assert stats.rejection_reasons == {"invalid_quantity": 3}
    assert list(cleaned["row_id"]) == [4]
    assert list(rejected["rejection_reason"]) == ["invalid_quantity"] * 3


def test_transform_rejects_bad_dates_with_reason():
    df = pd.DataFrame([
        _base_row(**{"Row ID": 1, "Order Date": "not-a-date"}),
        _base_row(**{"Row ID": 2, "Ship Date": "2011-99-99"}),
        _base_row(**{"Row ID": 3}),
    ])
    cleaned, rejected, stats = transform_data(df)

    assert stats.total_rows == 3
    assert stats.valid_rows == 1
    assert stats.rejected_rows == 2
    assert stats.rejection_reasons == {"invalid_date": 2}
    assert list(cleaned["row_id"]) == [3]
    assert list(rejected["rejection_reason"]) == ["invalid_date"] * 2


def test_transform_combines_multiple_rejection_reasons():
    df = pd.DataFrame([
        _base_row(**{"Row ID": 1, "Order ID": None, "Quantity": -1, "Order Date": "bad"}),
    ])
    cleaned, rejected, stats = transform_data(df)

    assert cleaned.empty
    assert stats.rejected_rows == 1
    assert rejected.iloc[0]["rejection_reason"] == "missing_id; invalid_quantity; invalid_date"


def test_transform_zero_sales_sets_nan_profit_margin():
    df = pd.DataFrame([_base_row(**{"Row ID": 1, "Sales": 0.0, "Profit": 0.0})])
    cleaned, _, stats = transform_data(df)

    assert stats.valid_rows == 1
    assert math.isnan(cleaned.iloc[0]["profit_margin"])


def test_transform_empty_dataframe():
    df = pd.DataFrame(columns=list(_base_row().keys()))
    cleaned, rejected, stats = transform_data(df)

    assert stats == TransformStats(
        total_rows=0,
        valid_rows=0,
        rejected_rows=0,
        rejection_reasons={},
    )
    assert cleaned.empty
    assert rejected.empty
    assert "row_id" in cleaned.columns
    assert "rejection_reason" in rejected.columns


def test_write_quarantine_writes_csv_and_skips_when_empty(tmp_path: Path):
    empty_df = pd.DataFrame(columns=["Row ID", "rejection_reason"])
    out_path = tmp_path / "quarantine" / "rejected.csv"
    assert write_quarantine(empty_df, out_path) is None
    assert not out_path.exists()

    df = pd.DataFrame([_base_row(**{"Row ID": 1, "Quantity": -3})])
    _, rejected, _ = transform_data(df)
    written = write_quarantine(rejected, out_path)
    assert written == out_path
    assert out_path.exists()
    loaded = pd.read_csv(out_path)
    assert len(loaded) == 1
    assert loaded.iloc[0]["rejection_reason"] == "invalid_quantity"
