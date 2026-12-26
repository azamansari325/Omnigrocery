from typing import Optional
from rapidfuzz import process, fuzz, utils
from sqlalchemy.orm import Session

from .. import models
from .catalog_matcher import get_item_category

MATCH_THRESHOLD = 70
TIEBREAK_MARGIN = 8


def best_match_in_store(item_name: str, store_prices: list[models.ScrapedPrice], category: Optional[str] = None):
    candidates = store_prices
    if category:
        category_matches = [p for p in store_prices if p.category == category]
        if category_matches:
            candidates = category_matches  # fall back to full store list only if category has no data yet

    if not candidates:
        return None

    choices = {p.product_name: p for p in candidates}

    results = process.extract(
        item_name, choices.keys(), scorer=fuzz.token_set_ratio,
        processor=utils.default_process, score_cutoff=MATCH_THRESHOLD, limit=5,
    )
    if not results:
        return None

    top_score = results[0][1]
    close_candidates = [r for r in results if top_score - r[1] <= TIEBREAK_MARGIN]
    best_name = min(close_candidates, key=lambda r: len(r[0]))[0]
    return choices[best_name]

def build_comparison(db: Session, user_id: int, selected_ids: list[int] = None) -> dict:
    query = db.query(models.ShoppingListItem).filter(
        models.ShoppingListItem.user_id == user_id,
        models.ShoppingListItem.is_purchased == False,  # noqa: E712
    )
    if selected_ids:
        query = query.filter(models.ShoppingListItem.id.in_(selected_ids))

    shopping_items = query.all()

    all_prices = db.query(models.ScrapedPrice).all()
    store_names = sorted({p.store_name for p in all_prices})
    prices_by_store = {store: [p for p in all_prices if p.store_name == store] for store in store_names}

    store_results = []
    for store in store_names:
        total = 0.0
        found_count = 0
        missing_count = 0
        item_results = []

        for shopping_item in shopping_items:
            category = get_item_category(db, shopping_item.item_name)
            match = best_match_in_store(shopping_item.item_name, prices_by_store[store], category)

            if match:
                total += match.price * shopping_item.quantity
                found_count += 1
                item_results.append({"item_name": shopping_item.item_name, "matched_product": match.product_name, "price": match.price, "found": True})
            else:
                missing_count += 1
                item_results.append({"item_name": shopping_item.item_name, "matched_product": None, "price": None, "found": False})

        store_results.append({"store_name": store, "total": round(total, 2), "items_found": found_count, "items_missing": missing_count, "items": item_results})

    eligible = [s for s in store_results if s["items_found"] > 0]
    cheapest = min(eligible, key=lambda s: s["total"])["store_name"] if eligible else None
    last_refreshed = max((p.scraped_at for p in all_prices), default=None)

    return {"stores": store_results, "cheapest_store": cheapest, "last_refreshed": last_refreshed}