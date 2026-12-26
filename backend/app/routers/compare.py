from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from .. import models, schemas
from typing import List, Optional
from ..database import get_db
from ..security import get_current_user
from ..services.price_comparator import build_comparison, best_match_in_store

from datetime import date, timedelta
from ..services.catalog_matcher import find_best_catalog_match
from ..services.shelf_life_predictor import predict_shelf_life_days
from ..services.catalog_matcher import get_item_category

router = APIRouter(prefix="/compare", tags=["Price Compare"])


@router.post("", response_model=schemas.CompareResponse)
def get_comparison(
    selected_item_ids: Optional[List[int]] = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Fast -- reads whatever is currently cached in scraped_prices. No scraping happens here."""
    result = build_comparison(db, current_user.id, selected_item_ids)
    return result

@router.post("/buy-now")
def buy_now(
    payload: schemas.BuyNowRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    Commits the current shopping list against ONE chosen store: every item
    that has a matched price at that store gets a real inventory entry
    (real price, predicted expiry) and is removed from the shopping list.
    Items with no match at this store are left untouched -- the user can
    buy those elsewhere or address the catalog-matching gap separately.
    """
    query = db.query(models.ShoppingListItem).filter(models.ShoppingListItem.user_id == current_user.id)
    if payload.selected_item_ids:
        query = query.filter(models.ShoppingListItem.id.in_(payload.selected_item_ids))

    shopping_items = query.all()

    if not shopping_items:
        return {"purchased_count": 0, "total_spent": 0.0, "message": "Shopping list is empty."}

    store_prices = (
        db.query(models.ScrapedPrice)
        .filter(models.ScrapedPrice.store_name == payload.store_name)
        .all()
    )

    today = date.today()
    purchased_count = 0
    total_spent = 0.0

    for item in shopping_items:
        category = get_item_category(db, item.item_name)
        match = best_match_in_store(item.item_name, store_prices, category)
        if not match:
            continue  # no price at this store -- skip, leave it on the list

        db.query(models.InventoryItem).filter(
            models.InventoryItem.user_id == current_user.id,
            models.InventoryItem.item_name == item.item_name,
            models.InventoryItem.is_consumed == False,  # noqa: E712
            models.InventoryItem.expiry_date.isnot(None),
            models.InventoryItem.expiry_date < today,
        ).update({"is_consumed": True}, synchronize_session=False)

        # Stop stale expired-unused rows from re-triggering the same
        # suggestion again after this item is repurchased

        catalog_match = find_best_catalog_match(db, item.item_name)
        expiry = None
        if catalog_match:
            predicted_days = predict_shelf_life_days(category=catalog_match.category, storage_status="Pantry")
            expiry = today + timedelta(days=predicted_days)

        inventory_item = models.InventoryItem(
            user_id=current_user.id,
            receipt_id=None,
            item_name=catalog_match.clean_name if catalog_match else item.item_name,
            raw_ocr_text=item.item_name,
            quantity=item.quantity,
            price=match.price,
            purchase_date=today,
            expiry_date=expiry,
            storage_status="Pantry",
        )
        db.add(inventory_item)
        db.delete(item)

        total_spent += match.price * item.quantity
        purchased_count += 1

    db.commit()
    return {
        "purchased_count": purchased_count,
        "total_spent": round(total_spent, 2),
        "message": f"Bought {purchased_count} items from {payload.store_name}.",
    }