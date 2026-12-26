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

# ==========================================
# 5. SHOPPING LIST SCHEMAS
# ==========================================
class ShoppingListItemCreate(BaseModel):
    item_name: str
    quantity: int = 1
    notes: Optional[str] = None

class ShoppingListItemUpdate(BaseModel):
    item_name: Optional[str] = None
    quantity: Optional[int] = None
    notes: Optional[str] = None
    is_purchased: Optional[bool] = None

class ShoppingListItemResponse(BaseModel):
    id: int
    user_id: int
    item_name: str
    quantity: int
    notes: Optional[str] = None
    is_purchased: bool
    is_suggested: bool
    created_at: datetime

    class Config:
        from_attributes = True

# ==========================================
# 6. BUDGET SCHEMAS
# ==========================================
class BudgetUpdate(BaseModel):
    monthly_limit: float = Field(..., ge=0)

class BudgetResponse(BaseModel):
    monthly_limit: float
    current_month_spent: float
    remaining: float
    percent_used: float
    alert_level: str  # "safe", "warning", "exceeded"

class CategorySpending(BaseModel):
    category: str
    amount: float

class BudgetBreakdownResponse(BaseModel):
    period: str
    total_spent: float
    categories: List[CategorySpending]

# ==========================================
# 7. PRICE COMPARISON SCHEMAS
# ==========================================
class CompareItemResult(BaseModel):
    item_name: str
    matched_product: Optional[str] = None
    price: Optional[float] = None
    found: bool

class CompareStoreResult(BaseModel):
    store_name: str
    total: float
    items_found: int
    items_missing: int
    items: List[CompareItemResult]

class CompareResponse(BaseModel):
    stores: List[CompareStoreResult]
    cheapest_store: Optional[str] = None
    last_refreshed: Optional[datetime] = None

# ==========================================
# 8. PASSWORD RESET SCHEMAS
# ==========================================
class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    email: EmailStr
    code: str
    new_password: str = Field(..., min_length=6)

# ==========================================
# 8. PUSH NOTIFICATION
# ==========================================
class DeviceTokenRegister(BaseModel):
    fcm_token: str

class BuyNowRequest(BaseModel):
    store_name: str
    selected_item_ids: Optional[List[int]] = None


    