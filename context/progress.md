# 📈 Project Progress

* [x] Environment & toolchain initialization (VS Code, Flutter, Conda Python 3.14).
* [x] Android SDK relocation (`C:\src\Android\sdk`) and Android toolchain verification.
* [x] PostgreSQL instance set up & initial database creation (`omnigrocery_db`).
* [x] Backend project scaffolding (`backend/app`).
* [x] Database connection setup (`database.py`, `config.py`, `.env`).
* [x] Verification script executed successfully (`test_db.py`).
* [x] Core SQLAlchemy relational models defined (`models.py`).
* [x] Pydantic schemas built (`schemas.py`).
* [x] FastAPI auto-table creation on boot verified (`main.py`).
* [x] Password hashing & JWT utilities built (`security.py`) using passlib (bcrypt) and python-jose.
* [x] Authentication routes implemented (`routers/auth.py`): `POST /auth/register`, `POST /auth/login`.
* [x] Protected route pattern established (`routers/users.py`): `GET /users/me` using `get_current_user` dependency.
* [x] Full auth flow verified end-to-end via Swagger UI: register → login → token → protected route.
* [x] `product_catalog` populated via ingestion script (`scripts/ingest_product_catalog.py`) from the Perishable Goods (Expiry Prediction) dataset — 63 unique products with median shelf-life values.
* [x] Donut (donut-base-finetuned-cord-v2) OCR pipeline integrated (`services/donut_pipeline.py`) for structured receipt extraction, no separate text-parsing step required.
* [x] `POST /receipts/upload` implemented (`routers/receipts.py`): accepts image upload, runs Donut inference, saves receipt + line items, fuzzy-matches items against `product_catalog` for auto expiry-date prediction.
* [x] `GET /inventory` implemented (`routers/inventory.py`) with filters for `storage_status`, `is_consumed`, and `expiring_within_days`, sorted by soonest expiry.
* [x] End-to-end flow verified: register → login → upload receipt → auto-created inventory items → filtered inventory retrieval, scoped correctly per user.