"""
backend/scripts/ingest_local_catalog.py

Expands product_catalog with real, local Pakistani products collected from
Pandamart and Marhaba (the same manually-collected CSV used for the
Compare feature's scraped_prices table -- see ingest_manual_prices.py).

Two ways a product's shelf life gets filled in, depending on its category:
    1. MODEL_CATEGORIES: the 10 categories the V1 shelf-life model was
       trained on -- shelf life is predicted directly via the trained model.
    2. REFERENCE_CATEGORIES: categories with no equivalent in the training
       data (Oil & Ghee, Noodles & Pasta) -- shelf life uses a fixed,
       honest reference value instead of a meaningless model guess (same
       approach used earlier for FoodKeeper's Rice/Flour/Sugar/Oils).

Any category outside both lists is skipped and reported, not silently
guessed at.

Run from the backend/ directory:
    python scripts/ingest_local_catalog.py
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import ProductCatalog
from app.services.shelf_life_predictor import predict_shelf_life_days

CSV_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "datasets",
    "local product catalog.csv",
)

MODEL_CATEGORIES = {
    "Bakery", "Meat", "Seafood", "Deli", "Produce",
    "Beverages", "Dairy", "Frozen_Meals", "Ready_To_Eat", "Pharmaceuticals",
}

# Fixed reference shelf-life values (days) for categories with no equivalent
# in the trained model -- standard, well-established shelf-stable pantry
# staple lifespans, not model predictions.
REFERENCE_CATEGORIES = {
    "Oil & Ghee": 365,
    "Noodles & Pasta": 540,
}

DEFAULT_STORAGE_STATUS = "Pantry"


def resolve_shelf_life(category: str) -> int | None:
    if category in MODEL_CATEGORIES:
        return predict_shelf_life_days(category=category, storage_status=DEFAULT_STORAGE_STATUS)
    if category in REFERENCE_CATEGORIES:
        return REFERENCE_CATEGORIES[category]
    return None  # unrecognized -- caller should skip


def load_and_clean(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)

    required = {"product_name", "category"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"CSV is missing required columns: {missing}")

    df["product_name"] = df["product_name"].astype(str).str.strip().str.title()
    df["category"] = df["category"].astype(str).str.strip().str.title()

    known = MODEL_CATEGORIES | set(REFERENCE_CATEGORIES.keys())
    unknown = set(df["category"].unique()) - known
    if unknown:
        print(f"⚠️  Skipping {len(df[df['category'].isin(unknown)])} rows with "
              f"unrecognized categories: {unknown}")
        df = df[df["category"].isin(known)]

    df = df.dropna(subset=["product_name", "category"])
    df = df.drop_duplicates(subset=["product_name", "category"])

    return df[["product_name", "category"]]


def ingest(df: pd.DataFrame, db: Session) -> tuple[int, int]:
    inserted = 0
    skipped = 0

    existing = {
        (p.clean_name, p.category)
        for p in db.query(ProductCatalog.clean_name, ProductCatalog.category).all()
    }

    for _, row in df.iterrows():
        key = (row["product_name"], row["category"])
        if key in existing:
            skipped += 1
            continue

        shelf_life = resolve_shelf_life(row["category"])
        if shelf_life is None:
            skipped += 1
            continue

        entry = ProductCatalog(
            barcode=None,
            clean_name=row["product_name"],
            category=row["category"],
            estimated_shelf_life_days=shelf_life,
        )
        db.add(entry)
        existing.add(key)
        inserted += 1

    db.commit()
    return inserted, skipped


def main():
    print(f"Reading local product data from: {CSV_PATH}")
    if not os.path.exists(CSV_PATH):
        print("❌ File not found. Check CSV_PATH at the top of this script.")
        return

    df = load_and_clean(CSV_PATH)
    print(f"Cleaned data: {len(df)} unique local products across "
          f"categories: {sorted(df['category'].unique())}")

    db = SessionLocal()
    try:
        inserted, skipped = ingest(df, db)
        print(f"✅ Done. Inserted: {inserted}, Skipped (already existed or unrecognized): {skipped}")
    finally:
        db.close()


if __name__ == "__main__":
    main()