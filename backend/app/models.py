from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Boolean, Date
from sqlalchemy.orm import relationship
import datetime
from .database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    receipts = relationship("Receipt", back_populates="user", cascade="all, delete-orphan")
    inventory_items = relationship("InventoryItem", back_populates="user", cascade="all, delete-orphan")
    shopping_list_items = relationship("ShoppingListItem", back_populates="user", cascade="all, delete-orphan")
    budget = relationship("Budget", back_populates="user", uselist=False, cascade="all, delete-orphan")

class Receipt(Base):
    __tablename__ = "receipts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    shop_name = Column(String, nullable=True)
    total_amount = Column(Float, default=0.0)
    scanned_at = Column(DateTime, default=datetime.datetime.utcnow)
    image_path = Column(String, nullable=True) # Reference to where the raw receipt image is stored

    # Relationships
    user = relationship("User", back_populates="receipts")
    items = relationship("InventoryItem", back_populates="receipt")


class InventoryItem(Base):
    __tablename__ = "inventory_items"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    receipt_id = Column(Integer, ForeignKey("receipts.id", ondelete="SET NULL"), nullable=True)
    
    item_name = Column(String, nullable=False)        # E.g., "Low-Fat Milk"
    raw_ocr_text = Column(String, nullable=True)      # E.g., "MILK 1L LOPLP" (for debugging/retraining)
    quantity = Column(Integer, default=1)
    price = Column(Float, default=0.0)
    
    # Dates for automated tracking
    purchase_date = Column(Date, default=datetime.date.today)
    expiry_date = Column(Date, nullable=True)         # Calculated by your AI model
    is_consumed = Column(Boolean, default=False)      # Track if user finished it
    storage_status = Column(String, default="Pantry") # Pantry, Fridge, Freezer

    # Relationships
    user = relationship("User", back_populates="inventory_items")
    receipt = relationship("Receipt", back_populates="items")

    expiry_notified = Column(Boolean, default=False)

class ProductCatalog(Base):
    """
    Reference table built from your 4 datasets. 
    Helps normalize raw OCR text to known products and guess shelf-life.
    """
    __tablename__ = "product_catalog"

    id = Column(Integer, primary_key=True, index=True)
    barcode = Column(String, unique=True, index=True, nullable=True)
    clean_name = Column(String, nullable=False)       # E.g., "Nestle Milkpak 1L"
    category = Column(String, nullable=False)         # E.g., "Dairy"
    estimated_shelf_life_days = Column(Integer, default=7)

class ShoppingListItem(Base):
    __tablename__ = "shopping_list_items"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)

    item_name = Column(String, nullable=False)
    quantity = Column(Integer, default=1)
    notes = Column(String, nullable=True)  # e.g. "get the organic one"
    is_purchased = Column(Boolean, default=False)
    is_suggested = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User", back_populates="shopping_list_items")

class Budget(Base):
    __tablename__ = "budgets"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    monthly_limit = Column(Float, default=0.0)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    user = relationship("User", back_populates="budget")
    last_notified_alert_level = Column(String, nullable=True)  # "safe" / "warning" / "exceeded"

class ScrapedPrice(Base):
    __tablename__ = "scraped_prices"

    id = Column(Integer, primary_key=True, index=True)
    store_name = Column(String, nullable=False)       # "Pandamart", "Marhaba"
    product_name = Column(String, nullable=False)
    category = Column(String, nullable=True)
    price = Column(Float, nullable=False)
    package_size = Column(String, nullable=True)
    source_url = Column(String, nullable=True)
    is_manual = Column(Boolean, default=False)          # True for Marhaba's hand-collected CSV data
    scraped_at = Column(DateTime, default=datetime.datetime.utcnow)

class PasswordResetCode(Base):
    __tablename__ = "password_reset_codes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    code_hash = Column(String, nullable=False)  # hashed, never store the raw code
    expires_at = Column(DateTime, nullable=False)
    is_used = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class DeviceToken(Base):
    __tablename__ = "device_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    fcm_token = Column(String, unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)