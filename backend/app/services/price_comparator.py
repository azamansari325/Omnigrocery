"""
app/services/price_comparator.py

Builds a store-by-store price comparison for the current user's shopping
list, using whatever is currently cached in scraped_prices (populated by
the scraper modules or manually via the Marhaba CSV import).

This does NOT trigger scraping itself -- see routers/compare.py for the
explicit /compare/refresh endpoint that does. This module only reads the
cache and matches it against the shopping list.
"""

from typing import Optional
from rapidfuzz import process, fuzz, utils
from sqlalchemy.orm import Session

from .. import models

MATCH_THRESHOLD = 70


def _best_match_in_store(item_name: str, store_prices: list[models.ScrapedPrice]):
    if not store_prices:
        return None

    choices = {p.product_name: p for p in store_prices}
    result = process.extractOne(
        item_name,
        choices.keys(),
        scorer=fuzz.token_set_ratio,
        score_cutoff=MATCH_THRESHOLD,
        processor=utils.default_process,  # normalizes case + punctuation on both sides
    )
    if result is None:
        return None

    matched_name, _, _ = result
    return choices[matched_name]


def build_comparison(db: Session, user_id: int) -> dict:
    shopping_items = (
        db.query(models.ShoppingListItem)
        .filter(
            models.ShoppingListItem.user_id == user_id,
            models.ShoppingListItem.is_purchased == False,  # noqa: E712
        )
        .all()
    )

    all_prices = db.query(models.ScrapedPrice).all()
    store_names = sorted({p.store_name for p in all_prices})

    prices_by_store: dict[str, list[models.ScrapedPrice]] = {
        store: [p for p in all_prices if p.store_name == store] for store in store_names
    }

    store_results = []
    for store in store_names:
        total = 0.0
        found_count = 0
        missing_count = 0
        item_results = []

        for shopping_item in shopping_items:
            match = _best_match_in_store(shopping_item.item_name, prices_by_store[store])

            if match:
                line_total = match.price * shopping_item.quantity
                total += line_total
                found_count += 1
                item_results.append({
                    "item_name": shopping_item.item_name,
                    "matched_product": match.product_name,
                    "price": match.price,
                    "found": True,
                })
            else:
                missing_count += 1
                item_results.append({
                    "item_name": shopping_item.item_name,
                    "matched_product": None,
                    "price": None,
                    "found": False,
                })

        store_results.append({
            "store_name": store,
            "total": round(total, 2),
            "items_found": found_count,
            "items_missing": missing_count,
            "items": item_results,
        })

    # Cheapest store = lowest total among stores that found at least one item
    # (a store with zero matches isn't a meaningful "cheapest")
    eligible = [s for s in store_results if s["items_found"] > 0]
    cheapest = min(eligible, key=lambda s: s["total"])["store_name"] if eligible else None

    last_refreshed = max((p.scraped_at for p in all_prices), default=None)

    return {
        "stores": store_results,
        "cheapest_store": cheapest,
        "last_refreshed": last_refreshed,
    }