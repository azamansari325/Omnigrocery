"""
backend/scripts/ingest_product_catalog.py

Reads the Perishable Goods dataset (Dataset 1) and populates the
`product_catalog` table with cleaned, de-duplicated product entries.

Run from the backend/ directory:
    python scripts/ingest_product_catalog.py
"""

import sys
import os

# Allow this script to import from the app/ package when run directly
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import ProductCatalog

# ----------------------------------------------------------------
# CONFIG — adjust this if your actual filename differs
# ----------------------------------------------------------------
DATASET_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "datasets",
    "Expiry Prediction.csv",  # <-- change this line if the real filename differs
)


def load_and_clean(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)

    required_cols = {"product_name", "category", "shelf_life_days"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(
            f"Dataset is missing expected columns: {missing}. "
            f"Found columns: {list(df.columns)}"
        )

    # Keep only the columns we need
    df = df[["product_name", "category", "shelf_life_days"]].copy()

    # Drop rows with missing essentials
    df = df.dropna(subset=["product_name", "category", "shelf_life_days"])

    # Normalize text: trim whitespace, title-case names for consistency
    df["product_name"] = df["product_name"].astype(str).str.strip().str.title()
    df["category"] = df["category"].astype(str).str.strip().str.title()

    # Ensure shelf_life_days is a positive integer
    df["shelf_life_days"] = pd.to_numeric(df["shelf_life_days"], errors="coerce")
    df = df.dropna(subset=["shelf_life_days"])
    df["shelf_life_days"] = df["shelf_life_days"].round().astype(int)
    df = df[df["shelf_life_days"] > 0]

    # The raw dataset has one row per transaction/record, so the same
    # product name can repeat many times with slightly different shelf
    # lives (due to spoilage variance). Group by (product_name, category)
    # and take the median shelf life as the representative value.
    grouped = (
        df.groupby(["product_name", "category"], as_index=False)["shelf_life_days"]
        .median()
    )
    grouped["shelf_life_days"] = grouped["shelf_life_days"].round().astype(int)

    return grouped


def ingest(df: pd.DataFrame, db: Session) -> tuple[int, int]:
    inserted = 0
    skipped = 0

    # Preload existing (clean_name, category) pairs to avoid duplicate inserts
    existing = {
        (p.clean_name, p.category)
        for p in db.query(ProductCatalog.clean_name, ProductCatalog.category).all()
    }

    for _, row in df.iterrows():
        key = (row["product_name"], row["category"])
        if key in existing:
            skipped += 1
            continue

        entry = ProductCatalog(
            barcode=None,
            clean_name=row["product_name"],
            category=row["category"],
            estimated_shelf_life_days=int(row["shelf_life_days"]),
        )
        db.add(entry)
        existing.add(key)
        inserted += 1

    db.commit()
    return inserted, skipped


def main():
    print(f"Reading dataset from: {DATASET_PATH}")
    if not os.path.exists(DATASET_PATH):
        print(f"❌ File not found. Check DATASET_PATH at the top of this script.")
        return

    df = load_and_clean(DATASET_PATH)
    print(f"Cleaned dataset: {len(df)} unique (product_name, category) entries.")

    db = SessionLocal()
    try:
        inserted, skipped = ingest(df, db)
        print(f"✅ Done. Inserted: {inserted}, Skipped (already existed): {skipped}")
    finally:
        db.close()


if __name__ == "__main__":
    main()