from datetime import date, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..security import get_current_user
from ..services.catalog_matcher import find_best_catalog_match

router = APIRouter(prefix="/inventory", tags=["Inventory"])

from ..services.shelf_life_predictor import predict_shelf_life_days
from .. import models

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
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inventory item not found.")

    update_data = payload.dict(exclude_unset=True)

    # If storage_status changed and the user didn't also manually set an expiry_date,
    # re-predict expiry based on the new storage location.
    if "storage_status" in update_data and "expiry_date" not in update_data:
        catalog_match = find_best_catalog_match(db, item.raw_ocr_text or item.item_name)
        if catalog_match:
            predicted_days = predict_shelf_life_days(
                category=catalog_match.category,
                storage_status=update_data["storage_status"],
            )
            item.purchase_date = item.purchase_date or date.today()
            update_data["expiry_date"] = item.purchase_date + timedelta(days=predicted_days)

    for field, value in update_data.items():
        setattr(item, field, value)

    db.commit()
    db.refresh(item)
    return item
