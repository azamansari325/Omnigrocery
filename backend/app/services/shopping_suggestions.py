"""
app/services/shopping_suggestions.py

Phase 1 "ReCANet-lite" logic: a simple, explainable rule-based approach to
suggesting repeat purchases and expired-item restocks, usable from day one
without requiring the historical basket data a real ReCANet model needs
(the classic cold-start problem for a brand-new app with no purchase
history yet).

Two suggestion sources:
1. Repeat-purchase interval: for items a user has bought 2+ times, compute
   their average days-between-purchases, and suggest re-buying once that
   interval has passed since their last purchase.
2. Expired-and-unused restock: items that expired without being marked
   consumed get suggested back onto the list, since the user likely still
   needs them (they just went bad before being used).

This is a rule-based baseline, not a trained model. The plan is to
eventually replace/augment this with a ReCANet-inspired model trained on
real per-user purchase history once the app has accumulated enough of it
(a version trained and validated on the Dunnhumby benchmark dataset is
planned as a separate research deliverable in the meantime).
"""

from datetime import date
from collections import defaultdict
from sqlalchemy.orm import Session

from .. import models

MIN_PURCHASES_FOR_INTERVAL = 2


def _item_already_pending(db: Session, user_id: int, item_name: str) -> bool:
    existing = (
        db.query(models.ShoppingListItem)
        .filter(
            models.ShoppingListItem.user_id == user_id,
            models.ShoppingListItem.is_purchased == False,  # noqa: E712
            models.ShoppingListItem.item_name.ilike(item_name),
        )
        .first()
    )
    return existing is not None


def _suggest_repeat_purchases(db: Session, user_id: int) -> list[dict]:
    items = (
        db.query(models.InventoryItem)
        .filter(models.InventoryItem.user_id == user_id)
        .order_by(models.InventoryItem.purchase_date.asc())
        .all()
    )

    by_name = defaultdict(list)
    for item in items:
        by_name[item.item_name].append(item.purchase_date)

    suggestions = []
    today = date.today()

    for item_name, dates in by_name.items():
        if len(dates) < MIN_PURCHASES_FOR_INTERVAL:
            continue

        dates = sorted(dates)
        intervals = [(dates[i + 1] - dates[i]).days for i in range(len(dates) - 1)]
        intervals = [d for d in intervals if d > 0]
        if not intervals:
            continue

        avg_interval = round(sum(intervals) / len(intervals))
        last_purchase = dates[-1]
        days_since_last = (today - last_purchase).days

        if days_since_last >= avg_interval:
            suggestions.append({
                "item_name": item_name,
                "notes": f"You usually buy this every ~{avg_interval} days",
            })

    return suggestions


def _suggest_expired_restocks(db: Session, user_id: int) -> list[dict]:
    today = date.today()

    expired_items = (
        db.query(models.InventoryItem)
        .filter(
            models.InventoryItem.user_id == user_id,
            models.InventoryItem.is_consumed == False,  # noqa: E712
            models.InventoryItem.expiry_date.isnot(None),
            models.InventoryItem.expiry_date < today,
        )
        .all()
    )

    seen = set()
    suggestions = []
    for item in expired_items:
        if item.item_name in seen:
            continue
        seen.add(item.item_name)
        suggestions.append({
            "item_name": item.item_name,
            "notes": "Your last batch expired before it was used",
        })

    return suggestions


def sync_shopping_list_suggestions(db: Session, user_id: int) -> int:
    """
    Runs both suggestion rules and inserts any new, not-already-pending
    items into the user's shopping list. Returns how many were added.
    Safe to call every time the shopping list is loaded -- cheap query at
    this scale, and duplicate-checked so it won't spam repeated suggestions.
    """
    all_suggestions = _suggest_repeat_purchases(db, user_id) + _suggest_expired_restocks(db, user_id)

    added = 0
    for suggestion in all_suggestions:
        if _item_already_pending(db, user_id, suggestion["item_name"]):
            continue

        new_item = models.ShoppingListItem(
            user_id=user_id,
            item_name=suggestion["item_name"],
            quantity=1,
            notes=suggestion["notes"],
            is_suggested=True,
        )
        db.add(new_item)
        added += 1

    if added:
        db.commit()

    return added

def suggest_item_after_consumption(db: Session, user_id: int, item_name: str) -> bool:
    """Called right when an inventory item gets marked consumed -- the most
    direct 'I need to buy this again' signal there is, distinct from the
    expired-restock and repeat-interval triggers. Returns True if a new
    suggestion was added."""
    if _item_already_pending(db, user_id, item_name):
        return False

    new_item = models.ShoppingListItem(
        user_id=user_id,
        item_name=item_name,
        quantity=1,
        notes="You just finished your last one",
        is_suggested=True,
    )
    db.add(new_item)
    db.commit()
    return True