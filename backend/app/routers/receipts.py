import os
import re
import uuid
from datetime import date, timedelta

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session
from PIL import Image

from .. import models, schemas
from ..database import get_db
from ..security import get_current_user
from ..services.donut_pipeline import parse_receipt_image

router = APIRouter(prefix="/receipts", tags=["Receipts"])

UPLOAD_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uploads", "receipts"
)
os.makedirs(UPLOAD_DIR, exist_ok=True)

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/jpg"}


def _clean_price(raw: str) -> float:
    """Strip currency symbols/commas and safely convert to float."""
    if not raw:
        return 0.0
    digits = re.sub(r"[^\d.]", "", str(raw))
    try:
        return float(digits) if digits else 0.0
    except ValueError:
        return 0.0


def _match_catalog(db: Session, item_name: str):
    """Simple case-insensitive partial match against product_catalog."""
    clean = item_name.strip().title()
    return (
        db.query(models.ProductCatalog)
        .filter(models.ProductCatalog.clean_name.ilike(f"%{clean}%"))
        .first()
    )


@router.post("/upload", response_model=schemas.ReceiptResponse, status_code=status.HTTP_201_CREATED)
def upload_receipt(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(status_code=400, detail="Only JPEG/PNG receipt images are supported.")

    # Save the raw upload to disk with a unique filename
    ext = os.path.splitext(file.filename)[1] or ".jpg"
    unique_name = f"{uuid.uuid4().hex}{ext}"
    save_path = os.path.join(UPLOAD_DIR, unique_name)
    with open(save_path, "wb") as f:
        f.write(file.file.read())

    # Run Donut inference
    try:
        image = Image.open(save_path).convert("RGB")
        parsed = parse_receipt_image(image)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to parse receipt: {e}")

    menu = parsed.get("menu", [])
    if isinstance(menu, dict):
        menu = [menu]  # Donut returns a dict instead of a list when there's only one item

    total_info = parsed.get("total", {})
    total_price_raw = total_info.get("total_price") if isinstance(total_info, dict) else None
    total_amount = _clean_price(total_price_raw)

    receipt = models.Receipt(
        user_id=current_user.id,
        shop_name=None,
        total_amount=total_amount,
        image_path=save_path,
    )
    db.add(receipt)
    db.flush()  # assigns receipt.id without committing yet

    running_total = 0.0

    for entry in menu:
        raw_name = entry.get("nm", "").strip() if isinstance(entry, dict) else str(entry).strip()
        if not raw_name:
            continue

        price = _clean_price(entry.get("price", "")) if isinstance(entry, dict) else 0.0
        qty_raw = entry.get("cnt", "1") if isinstance(entry, dict) else "1"
        digits = re.sub(r"[^\d]", "", str(qty_raw))
        quantity = int(digits) if digits else 1

        running_total += price

        catalog_match = _match_catalog(db, raw_name)
        expiry = (
            date.today() + timedelta(days=catalog_match.estimated_shelf_life_days)
            if catalog_match
            else None
        )

        item = models.InventoryItem(
            user_id=current_user.id,
            receipt_id=receipt.id,
            item_name=catalog_match.clean_name if catalog_match else raw_name.title(),
            raw_ocr_text=raw_name,
            quantity=quantity,
            price=price,
            expiry_date=expiry,
            storage_status="Pantry",
        )
        db.add(item)

    # Fall back to summed item prices if Donut didn't extract a usable total
    if receipt.total_amount == 0.0 and running_total > 0:
        receipt.total_amount = running_total

    db.commit()
    db.refresh(receipt)
    return receipt