"""
backend/scripts/ingest_manual_prices.py

Ingests manually-collected reference prices (e.g. Marhaba, Pandamart --
stores that can't be live-scraped) into scraped_prices as is_manual=True
rows. These sit in the database and are used the
same way by the price comparator.

Expects a CSV with columns: store_name, product_name, category, price, package_size
(category is read but not stored -- scraped_prices has no category column,
since matching is purely fuzzy-name-based and never used it).

Safe to re-run: upserts by (store_name, product_name) rather than wiping
and reinserting, so updating a handful of prices doesn't require
re-entering the whole sheet.

Run from the backend/ directory:
    python scripts/ingest_manual_prices.py
"""

import os
import sys
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import re
import pandas as pd
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import ScrapedPrice

CSV_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "datasets",
    "price comparison dataset.csv",  # <-- change this line if your real filename differs
)


def parse_price(value) -> float | None:
    """Same robust extraction as the scrapers use -- handles 'Rs. 380',
    '1,050', stray currency symbols, etc."""
    text = str(value)
    match = re.search(r"\d[\d,]*\.\d{1,2}|\d[\d,]*", text)
    if not match:
        return None
    cleaned = match.group().replace(",", "")
    try:
        return float(cleaned)
    except ValueError:
        return None


def load_and_clean(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)

    required = {"store_name", "product_name", "price"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"CSV is missing required columns: {missing}. Found: {list(df.columns)}")

    df["store_name"] = df["store_name"].astype(str).str.strip()
    df["product_name"] = df["product_name"].astype(str).str.strip()
    df["category"] = df["category"].astype(str).str.strip()
    df["price"] = df["price"].apply(parse_price)

    if "package_size" in df.columns:
        df["package_size"] = df["package_size"].astype(str).str.strip().replace("nan", None)
    else:
        df["package_size"] = None

    df = df.dropna(subset=["store_name", "product_name", "price"])
    df = df[df["price"] > 0]

    return df


def upsert(df: pd.DataFrame, db: Session) -> tuple[int, int]:
    inserted = 0
    updated = 0
    now = datetime.utcnow()

    for _, row in df.iterrows():
        existing = (
            db.query(ScrapedPrice)
            .filter(
                ScrapedPrice.store_name == row["store_name"],
                ScrapedPrice.product_name == row["product_name"],
                ScrapedPrice.is_manual == True,  # noqa: E712
            )
            .first()
        )

        if existing:
            existing.price = row["price"]
            existing.package_size = row["package_size"]
            existing.category = row["category"]
            existing.scraped_at = now
            updated += 1
        else:
            entry = ScrapedPrice(
                store_name=row["store_name"],
                product_name=row["product_name"],
                category=row["category"],
                price=row["price"],
                package_size=row["package_size"],
                source_url=None,
                is_manual=True,
                scraped_at=now,
            )
            db.add(entry)
            inserted += 1

    db.commit()
    return inserted, updated


def main():
    print(f"Reading manual price data from: {CSV_PATH}")
    if not os.path.exists(CSV_PATH):
        print("❌ File not found. Check CSV_PATH at the top of this script.")
        return

    df = load_and_clean(CSV_PATH)
    print(f"Cleaned data: {len(df)} valid rows across stores: {sorted(df['store_name'].unique())}")

    db = SessionLocal()
    try:
        inserted, updated = upsert(df, db)
        print(f"✅ Done. Inserted: {inserted}, Updated (existing entries refreshed): {updated}")
    finally:
        db.close()


if __name__ == "__main__":
    main()