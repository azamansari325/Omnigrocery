from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from datetime import date, timedelta

from .. import models, schemas
from ..database import get_db
from ..security import get_current_user
from ..services.shopping_suggestions import sync_shopping_list_suggestions
from ..services.catalog_matcher import find_best_catalog_match
from ..services.shelf_life_predictor import predict_shelf_life_days

router = APIRouter(prefix="/shopping-list", tags=["Shopping List"])


@router.get("", response_model=List[schemas.ShoppingListItemResponse])
def get_shopping_list(
    is_purchased: Optional[bool] = Query(None, description="Filter by purchased status. Omit to get both."),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    sync_shopping_list_suggestions(db, current_user.id)
    query = db.query(models.ShoppingListItem).filter(
        models.ShoppingListItem.user_id == current_user.id
    )

    if is_purchased is not None:
        query = query.filter(models.ShoppingListItem.is_purchased == is_purchased)

    # Unpurchased items first, then newest first within each group
    items = query.order_by(
        models.ShoppingListItem.is_purchased.asc(),
        models.ShoppingListItem.created_at.desc(),
    ).all()

    return items


@router.post("", response_model=schemas.ShoppingListItemResponse, status_code=status.HTTP_201_CREATED)
def add_shopping_list_item(
    payload: schemas.ShoppingListItemCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    item = models.ShoppingListItem(
        user_id=current_user.id,
        item_name=payload.item_name,
        quantity=payload.quantity,
        notes=payload.notes,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/{item_id}", response_model=schemas.ShoppingListItemResponse)
def update_shopping_list_item(
    item_id: int,
    payload: schemas.ShoppingListItemUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    item = (
        db.query(models.ShoppingListItem)
        .filter(
            models.ShoppingListItem.id == item_id,
            models.ShoppingListItem.user_id == current_user.id,
        )
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shopping list item not found.")

    update_data = payload.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(item, field, value)

    db.commit()
    db.refresh(item)
    return item

@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_shopping_list_item(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    item = (
        db.query(models.ShoppingListItem)
        .filter(
            models.ShoppingListItem.id == item_id,
            models.ShoppingListItem.user_id == current_user.id,
        )
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shopping list item not found.")

    # If this suggestion was caused by a stale expired-and-unused inventory
    # item, dismiss that source too -- otherwise it just gets re-suggested
    # again on the next load.
    today = date.today()
    db.query(models.InventoryItem).filter(
        models.InventoryItem.user_id == current_user.id,
        models.InventoryItem.item_name == item.item_name,
        models.InventoryItem.is_consumed == False,  # noqa: E712
        models.InventoryItem.expiry_date.isnot(None),
        models.InventoryItem.expiry_date < today,
    ).update({"is_consumed": True}, synchronize_session=False)

    db.delete(item)
    db.commit()
    return None