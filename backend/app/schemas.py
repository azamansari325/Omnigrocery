from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime, date

# ==========================================
# 1. USER SCHEMAS
# ==========================================
class UserBase(BaseModel):
    name: str
    email: EmailStr

class UserCreate(UserBase):
    password: str = Field(..., min_length=6, description="Password must be at least 6 characters long")

class UserResponse(UserBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True  # Tells Pydantic to read data from SQLAlchemy ORM models


# ==========================================
# 2. INVENTORY ITEM SCHEMAS
# ==========================================
class InventoryItemBase(BaseModel):
    item_name: str
    quantity: int = 1
    price: float = 0.0
    storage_status: str = "Pantry" # Pantry, Fridge, Freezer

class InventoryItemCreate(InventoryItemBase):
    raw_ocr_text: Optional[str] = None
    expiry_date: Optional[date] = None

class InventoryItemUpdate(BaseModel):
    item_name: Optional[str] = None
    quantity: Optional[int] = None
    price: Optional[float] = None
    expiry_date: Optional[date] = None
    is_consumed: Optional[bool] = None
    storage_status: Optional[str] = None

class InventoryItemResponse(InventoryItemBase):
    id: int
    user_id: int
    receipt_id: Optional[int] = None
    purchase_date: date
    expiry_date: Optional[date] = None
    is_consumed: bool

    class Config:
        from_attributes = True


# ==========================================
# 3. RECEIPT SCHEMAS
# ==========================================
class ReceiptCreate(BaseModel):
    shop_name: Optional[str] = None
    total_amount: float = 0.0

class ReceiptResponse(BaseModel):
    id: int
    user_id: int
    shop_name: Optional[str] = None
    total_amount: float
    scanned_at: datetime
    image_path: Optional[str] = None
    items: List[InventoryItemResponse] = [] # Nested items list parsed from the receipt

    class Config:
        from_attributes = True


# ==========================================
# 4. PRODUCT CATALOG SCHEMAS (Reference Data)
# ==========================================
class ProductCatalogResponse(BaseModel):
    id: int
    barcode: Optional[str] = None
    clean_name: str
    category: str
    estimated_shelf_life_days: int

    class Config:
        from_attributes = True