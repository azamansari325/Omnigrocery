import os
import re
import uuid
from datetime import date, timedelta

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session
from PIL import Image
from typing import List

from .. import models, schemas
from ..database import get_db
from ..security import get_current_user
from ..services.donut_pipeline import parse_receipt_image
from ..services.shelf_life_predictor import predict_shelf_life_days
from ..services.catalog_matcher import find_best_catalog_match

router = APIRouter(prefix="/receipts", tags=["Receipts"])

UPLOAD_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uploads", "receipts"
)
os.makedirs(UPLOAD_DIR, exist_ok=True)

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/jpg", "image/webp"}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def _clean_price(raw: str) -> float:
    """Strip currency symbols/commas and safely convert to float."""
    if not raw:
        return 0.0
    digits = re.sub(r"[^\d.]", "", str(raw))
    try:
        return float(digits) if digits else 0.0
    except ValueError:
        return 0.0

def _to_text(value) -> str:
    """Flatten whatever Donut returns (str / dict / list / None) into a plain string."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, dict):
        # Prefer the obvious keys, otherwise join all values
        for key in ("nm", "name", "price", "unitprice", "cnt", "total_price"):
            if key in value:
                text = _to_text(value[key])
                if text:
                    return text
        return " ".join(t for t in (_to_text(v) for v in value.values()) if t)
    if isinstance(value, (list, tuple)):
        return " ".join(t for t in (_to_text(v) for v in value) if t)
    return str(value).strip()

@router.post("/upload", response_model=schemas.ReceiptResponse, status_code=status.HTTP_201_CREATED)
def upload_receipt(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    ext = os.path.splitext(file.filename or "")[1].lower()
    content_type_ok = file.content_type in ALLOWED_CONTENT_TYPES
    extension_ok = ext in ALLOWED_EXTENSIONS

    if not (content_type_ok or extension_ok):
        raise HTTPException(
            status_code=400,
            detail="Only JPEG, PNG, and WEBP receipt images are supported.",
        )

    # Save the raw upload to disk with a unique filename
    ext = os.path.splitext(file.filename or "")[1] or ".jpg"
    unique_name = f"{uuid.uuid4().hex}{ext}"
    save_path = os.path.join(UPLOAD_DIR, unique_name)
    with open(save_path, "wb") as f:
        f.write(file.file.read())

    # Run Donut inference
    try:
        image = Image.open(save_path).convert("RGB")
        parsed = parse_receipt_image(image)
        print("DONUT OUTPUT:", parsed)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to parse receipt: {e}")

    if isinstance(parsed, list):
        menu = parsed
        total_info = {}
    elif isinstance(parsed, dict):
        menu = parsed.get("menu", [])
        total_info = parsed.get("total", {})
    else:
        menu, total_info = [], {}

    if isinstance(menu, dict):
        menu = [menu]  # Donut returns a dict instead of a list for a single item
    elif not isinstance(menu, list):
        menu = []

    total_price_raw = total_info.get("total_price") if isinstance(total_info, dict) else None
    total_amount = _clean_price(_to_text(total_price_raw))

    receipt = models.Receipt(
        user_id=current_user.id,
        shop_name=None,
        total_amount=total_amount,
        image_path=save_path,
    )
    db.add(receipt)
    db.flush()

    running_total = 0.0

    for entry in menu:
        try:
            if isinstance(entry, dict):
                raw_name = _to_text(entry.get("nm"))
                price = _clean_price(_to_text(entry.get("price")))
                qty_digits = re.sub(r"[^\d]", "", _to_text(entry.get("cnt")))
            else:
                raw_name = _to_text(entry)
                price = 0.0
                qty_digits = ""

            if not raw_name:
                continue

            quantity = int(qty_digits) if qty_digits else 1
            running_total += price

            catalog_match = find_best_catalog_match(db, raw_name)
            expiry = None
            if catalog_match:
                predicted_days = predict_shelf_life_days(
                    category=catalog_match.category,
                    storage_status="Pantry",
                )
                expiry = date.today() + timedelta(days=predicted_days)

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
        except Exception as e:
            # One bad line item must never kill the whole upload
            print(f"Skipping malformed menu entry {entry!r}: {e}")
            continue

    if receipt.total_amount == 0.0 and running_total > 0:
        receipt.total_amount = running_total

    db.commit()
    db.refresh(receipt)
    return receipt

@router.get("", response_model=List[schemas.ReceiptResponse])
def get_receipts(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    receipts = (
        db.query(models.Receipt)
        .filter(models.Receipt.user_id == current_user.id)
        .order_by(models.Receipt.scanned_at.desc())
        .all()
    )
    return receipts