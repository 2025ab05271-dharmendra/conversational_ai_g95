"""Member 1 - Data layer.

Loads the Superstore CSV once, cleans it, and returns a pandas DataFrame.
The DataFrame is treated as READ-ONLY by every other module.
"""
from pathlib import Path
from typing import Optional

import pandas as pd

DEFAULT_CSV = Path(__file__).resolve().parent.parent / "data" / "superstore.csv"

REQUIRED_COLUMNS = [
    "Order ID", "Order Date", "Segment", "Region", "State", "City",
    "Category", "Sub-Category", "Product Name", "Sales", "Quantity",
    "Discount", "Profit",
]


def load_superstore(csv_path: Optional[Path] = None) -> pd.DataFrame:
    """Load and clean the dataset. Raises a clear error if the file is bad."""
    path = Path(csv_path) if csv_path else DEFAULT_CSV
    if not path.exists():
        raise FileNotFoundError(
            "Dataset not found at {}. Copy 'Sample - Superstore.csv' to data/superstore.csv".format(path)
        )

    # The Kaggle file is Windows-1252 encoded, so latin-1 avoids decode errors.
    df = pd.read_csv(path, encoding="latin-1")

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError("Dataset is missing required columns: {}".format(missing))

    df["Order Date"] = pd.to_datetime(df["Order Date"], format="%m/%d/%Y", errors="coerce")
    df = df.dropna(subset=["Order Date"]).copy()
    df["Year"] = df["Order Date"].dt.year
    df["Month"] = df["Order Date"].dt.strftime("%Y-%m")

    for col in ["Sales", "Quantity", "Discount", "Profit"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    # Strip stray whitespace in text columns so filters match reliably.
    for col in ["Segment", "Region", "State", "City", "Category", "Sub-Category"]:
        df[col] = df[col].astype(str).str.strip()

    return df.reset_index(drop=True)
