"""
app/services/catalog_matcher.py

Fuzzy matching between raw item text (e.g. OCR output from a receipt, like
"CHKN BREAST BNLESS" or "NESTLE FRESH MILK 1L") and product_catalog entries
(e.g. "Chicken Breast", "Milk").

Three layers make this work on real receipt text:
    1. Noise stripping: remove sizes/units ("1kg", "500g", "1l") that add
       no matching value and just dilute similarity scores.
    2. Abbreviation expansion: common grocery shorthand (CHKN -> chicken,
       BNLESS -> boneless, etc.) that character-similarity matching alone
       can't bridge, since abbreviations don't "look like" the full word.
    3. token_set_ratio scoring: robust to extra words (brand names, sizes)
       and word order, which plain WRatio handles poorly when comparing a
       short catalog name against a long noisy receipt string.
"""

import re
from typing import Optional
from rapidfuzz import process, fuzz
from sqlalchemy.orm import Session

from .. import models

MATCH_THRESHOLD = 70

# Common grocery receipt abbreviations -> full word. Expand this list over
# time as new unmatched abbreviations show up in real receipts.
ABBREVIATIONS = {
    "chkn": "chicken",
    "bnless": "boneless",
    "bnls": "boneless",
    "brst": "breast",
    "veg": "vegetable",
    "frzn": "frozen",
    "choc": "chocolate",
    "btr": "butter",
    "mlk": "milk",
    "ckd": "cooked",
    "org": "organic",
    "wht": "wheat",
    "grnd": "ground",
    "pkg": "package",
}

# Matches things like "1kg", "500g", "1l", "2pcs", "12oz" -- packaging/size
# noise that doesn't help match a product to its category.
SIZE_NOISE_PATTERN = re.compile(
    r"\b\d+(\.\d+)?\s*(kg|g|ml|l|lb|oz|pcs?|pack|ct)\b", re.IGNORECASE
)


def _clean_text(text: str) -> str:
    text = text.lower().strip()
    text = SIZE_NOISE_PATTERN.sub("", text)

    words = text.split()
    expanded = [ABBREVIATIONS.get(w, w) for w in words]
    text = " ".join(expanded)

    text = re.sub(r"[^\w\s]", " ", text)  # strip punctuation
    text = re.sub(r"\s+", " ", text).strip()
    return text


def find_best_catalog_match(
    db: Session, item_name: str
) -> Optional[models.ProductCatalog]:
    """
    Returns the best-matching ProductCatalog row for the given raw item
    name, or None if nothing scores above MATCH_THRESHOLD.
    """
    if not item_name or not item_name.strip():
        return None

    catalog_entries = db.query(models.ProductCatalog).all()
    if not catalog_entries:
        return None

    cleaned_query = _clean_text(item_name)
    if not cleaned_query:
        return None

    # Map cleaned catalog names -> original ORM row
    choices = {}
    for entry in catalog_entries:
        cleaned_name = _clean_text(entry.clean_name)
        choices[cleaned_name] = entry

    result = process.extractOne(
        cleaned_query,
        choices.keys(),
        scorer=fuzz.token_set_ratio,  # robust to extra words and word order
        score_cutoff=MATCH_THRESHOLD,
    )

    if result is None:
        return None

    matched_key, score, _ = result
    return choices[matched_key]

def get_item_category(db: Session, item_name: str) -> Optional[str]:
    """Resolves a shopping-list item's category via product_catalog, so it
    can be used to constrain price-comparison matching to the right
    category instead of matching on text alone."""
    match = find_best_catalog_match(db, item_name)
    return match.category if match else None