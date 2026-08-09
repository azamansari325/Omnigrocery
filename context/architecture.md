# 🏗️ Architecture & Database Schemas

## Folder Organization
```text
OMNIGROCERY/
├── .vscode/               # Editor workspace configurations
├── app_frontend/          # Flutter Mobile Application
├── backend/               # FastAPI, SQLAlchemy, ML Services
│   ├── app/
│   │   ├── main.py        # Entry point & DB auto-creation
│   │   ├── config.py      # Environment variables configuration
│   │   ├── database.py    # SQLAlchemy session engine
│   │   ├── models.py      # Relational DB ORM models
│   │   └── schemas.py     # Pydantic data validation contracts
│   ├── .env               # Database & application secrets
│   └── test_db.py         # Database connectivity verification script
├── context/               # Modular AI Context System (.md documentation files)
├── env/                   # Python Virtual / Conda Environment
└── requirements.txt       # Root dependency declarations

Database Schema Specs (backend/app/models.py)
users:
    id (PK, Integer, Indexed)
    name (String, Not Null)
    email (String, Unique, Indexed, Not Null)
    hashed_password (String, Not Null)
    created_at (DateTime)
receipts:
    id (PK, Integer, Indexed)
    user_id (FK -> users.id ON DELETE CASCADE)
    shop_name (String, Optional)
    total_amount (Float)
    scanned_at (DateTime)
    image_path (String, Optional)
inventory_items:
    id (PK, Integer, Indexed)
    user_id (FK -> users.id ON DELETE CASCADE)
    receipt_id (FK -> receipts.id ON DELETE SET NULL)
    item_name (String, Not Null)
    raw_ocr_text (String, Optional)
    quantity (Integer)
    price (Float)
    purchase_date (Date)
    expiry_date (Date, Optional)
    is_consumed (Boolean, Default: False)
    storage_status (String: "Pantry", "Fridge", "Freezer")
product_catalog:
    id (PK, Integer, Indexed)
    barcode (String, Unique, Optional)
    clean_name (String, Not Null)
    category (String, Not Null)
    estimated_shelf_life_days (Integer)