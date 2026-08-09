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