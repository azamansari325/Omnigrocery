from datetime import date, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..security import get_current_user

router = APIRouter(prefix="/inventory", tags=["Inventory"])


@router.get("", response_model=List[schemas.InventoryItemResponse])
def get_inventory(
    storage_status: Optional[str] = Query(
        None, description="Filter by 'Pantry', 'Fridge', or 'Freezer'"
    ),
    is_consumed: Optional[bool] = Query(
        None, description="Filter by consumed status. Omit to get both."
    ),
    expiring_within_days: Optional[int] = Query(
        None, description="Only return items expiring within N days from today."
    ),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    query = db.query(models.InventoryItem).filter(
        models.InventoryItem.user_id == current_user.id
    )

    if storage_status is not None:
        query = query.filter(models.InventoryItem.storage_status == storage_status)

    if is_consumed is not None:
        query = query.filter(models.InventoryItem.is_consumed == is_consumed)
    else:
        # Default behavior: hide consumed items unless explicitly asked for,
        # since "my current shelf" shouldn't include things already eaten.
        query = query.filter(models.InventoryItem.is_consumed == False)  # noqa: E712

    if expiring_within_days is not None:
        cutoff = date.today() + timedelta(days=expiring_within_days)
        query = query.filter(
            models.InventoryItem.expiry_date.isnot(None),
            models.InventoryItem.expiry_date <= cutoff,
        )

    # Soonest-expiring items first; items with no known expiry date sort last
    items = query.order_by(
        models.InventoryItem.expiry_date.is_(None),
        models.InventoryItem.expiry_date.asc(),
    ).all()

    return items

@router.patch("/{item_id}", response_model=schemas.InventoryItemResponse)
def update_inventory_item(
    item_id: int,
    payload: schemas.InventoryItemUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    item = (
        db.query(models.InventoryItem)
        .filter(
            models.InventoryItem.id == item_id,
            models.InventoryItem.user_id == current_user.id,
        )
        .first()
    )
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory item not found.",
        )

    # Only apply fields the client actually sent — untouched fields stay as-is
    update_data = payload.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(item, field, value)

    db.commit()
    db.refresh(item)
    return item