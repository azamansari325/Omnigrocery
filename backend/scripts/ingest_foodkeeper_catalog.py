"""
backend/scripts/ingest_foodkeeper_catalog.py

Ingests the USDA FoodKeeper dataset (real, authoritative food-safety shelf
life data from FSIS) into product_catalog.

File structure notes:
    - Each row in the "Product" and "Category" sheets is a list of
      single-key objects (an artifact of the Excel->JSON export), so we
      flatten each row into a normal dict first.
    - We prefer the DOP_* fields (Date-Of-Purchase) over the plain fields,
      since DOP measures shelf life FROM THE DAY THE ITEM WAS PURCHASED --
      exactly how this app already tracks purchase_date -> expiry_date.
      The non-DOP fields measure shelf life from other reference points
      (e.g. "date printed on package"), which we can't replicate, so they're
      only used as a fallback when no DOP data exists for that storage type.
    - For each product we prefer Pantry data (since new inventory items
      default to storage_status="Pantry"), falling back to Refrigerate,
      then Freeze if Pantry data isn't available for that item.
    - We use the MIN of each min/max range as a conservative estimate --
      safer for a food-waste app to under-promise shelf life than over-promise it.

Run from the backend/ directory:
    python scripts/ingest_foodkeeper_catalog.py
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import ProductCatalog

DATASET_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "datasets",
    "foodkeeper.json",
)

METRIC_TO_DAYS = {
    "Days": 1,
    "Weeks": 7,
    "Months": 30,
    "Years": 365,
}

# Storage types to check, in priority order (matches app's default storage_status)
STORAGE_PRIORITY = [
    ("DOP_Pantry_Min", "DOP_Pantry_Metric", "Pantry_Min", "Pantry_Metric"),
    ("DOP_Refrigerate_Min", "DOP_Refrigerate_Metric", "Refrigerate_Min", "Refrigerate_Metric"),
    ("DOP_Freeze_Min", "DOP_Freeze_Metric", "Freeze_Min", "Freeze_Metric"),
]


def flatten_row(row: list) -> dict:
    """Converts [{"ID": 1.0}, {"Name": "Butter"}, ...] into {"ID": 1.0, "Name": "Butter", ...}"""
    flat = {}
    for field in row:
        flat.update(field)
    return flat


def to_days(value, metric) -> int:
    if value is None or metric is None:
        return None
    multiplier = METRIC_TO_DAYS.get(metric)
    if multiplier is None:
        return None
    return round(float(value) * multiplier)


def resolve_shelf_life_days(product: dict):
    """Tries DOP fields first, then non-DOP fallback, across Pantry -> Fridge -> Freezer."""
    for dop_min_key, dop_metric_key, plain_min_key, plain_metric_key in STORAGE_PRIORITY:
        days = to_days(product.get(dop_min_key), product.get(dop_metric_key))
        if days:
            return days

        days = to_days(product.get(plain_min_key), product.get(plain_metric_key))
        if days:
            return days

    return None


def load_data():
    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        raw = json.load(f)

    sheets = {s["name"]: s["data"] for s in raw["sheets"]}

    categories = {}
    for row in sheets["Category"]:
        cat = flatten_row(row)
        categories[cat.get("ID")] = cat.get("Category_Name")

    products = []
    for row in sheets["Product"]:
        products.append(flatten_row(row))

    return products, categories


def build_catalog_entries(products: list, categories: dict) -> list:
    entries = []
    seen = set()

    for product in products:
        name = product.get("Name")
        subtitle = product.get("Name_subtitle")
        if not name:
            continue

        clean_name = f"{name} - {subtitle}" if subtitle else name
        clean_name = clean_name.strip().title()

        category_id = product.get("Category_ID")
        category = categories.get(category_id) or "Uncategorized"
        category = category.strip().title()

        shelf_life = resolve_shelf_life_days(product)
        if shelf_life is None:
            continue  # skip products with no usable shelf-life data at all

        key = (clean_name, category)
        if key in seen:
            continue
        seen.add(key)

        entries.append({
            "clean_name": clean_name,
            "category": category,
            "estimated_shelf_life_days": shelf_life,
        })

    return entries


def ingest(entries: list, db: Session) -> tuple[int, int]:
    inserted = 0
    skipped = 0

    existing = {
        (p.clean_name, p.category)
        for p in db.query(ProductCatalog.clean_name, ProductCatalog.category).all()
    }

    for entry in entries:
        key = (entry["clean_name"], entry["category"])
        if key in existing:
            skipped += 1
            continue

        row = ProductCatalog(
            barcode=None,
            clean_name=entry["clean_name"],
            category=entry["category"],
            estimated_shelf_life_days=entry["estimated_shelf_life_days"],
        )
        db.add(row)
        existing.add(key)
        inserted += 1

    db.commit()
    return inserted, skipped


def main():
    print(f"Reading dataset from: {DATASET_PATH}")
    if not os.path.exists(DATASET_PATH):
        print("❌ File not found. Check DATASET_PATH at the top of this script.")
        return

    products, categories = load_data()
    print(f"Loaded {len(products)} raw products, {len(categories)} categories.")

    entries = build_catalog_entries(products, categories)
    print(f"Built {len(entries)} usable catalog entries "
          f"(products with no shelf-life data at all were skipped).")

    db = SessionLocal()
    try:
        inserted, skipped = ingest(entries, db)
        print(f"✅ Done. Inserted: {inserted}, Skipped (already existed): {skipped}")
    finally:
        db.close()


if __name__ == "__main__":
    main()