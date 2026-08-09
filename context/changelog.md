# 📜 Changelog

## [0.4.0] - 2026-08
### Added
- `product_catalog` ingestion script (`scripts/ingest_product_catalog.py`) — cleans and de-duplicates the Perishable Goods dataset, inserts 63 products with median shelf-life values, safe to re-run without duplicating entries.
- Donut OCR pipeline (`app/services/donut_pipeline.py`) using `naver-clova-ix/donut-base-finetuned-cord-v2` for structured, OCR-free receipt extraction.
- `POST /receipts/upload` (`app/routers/receipts.py`): accepts a receipt image, runs Donut inference, persists the receipt and its line items, and auto-predicts expiry dates via catalog matching.
- `GET /inventory` (`app/routers/inventory.py`): returns the current user's inventory with optional filters for storage location, consumed status, and days-until-expiry, sorted soonest-expiring first.
### Notes
- Catalog matching is currently exact/substring-based; non-English or heavily abbreviated item names (as in the CORD sample receipts) won't match the current English-language catalog. This is a known limitation, not a bug — flagged for future fuzzy-matching work.

## [0.3.0] - 2026-07
### Added
- Password hashing and JWT token utilities (`app/security.py`) using `passlib[bcrypt]` and `python-jose`.
- Authentication endpoints (`app/routers/auth.py`): `/auth/register` and `/auth/login`.
- Protected route dependency `get_current_user` and first protected endpoint `/users/me` (`app/routers/users.py`).
### Fixed
- Resolved `bcrypt`/`passlib` version incompatibility (`AttributeError: module 'bcrypt' has no attribute '__about__'`) by pinning `bcrypt==4.0.1`.

## [0.2.0] - 2026-05
### Added
- Defined relational SQLAlchemy ORM models (`User`, `Receipt`, `InventoryItem`, `ProductCatalog`).
- Added Pydantic schemas in `schemas.py` for input validation and output serialization.
- Verified live PostgreSQL table instantiation via FastAPI startup script.

## [0.1.0] - 2026-05
### Added
- Configured backend skeleton with FastAPI & Uvicorn.
- Established `.env` and `database.py` session management.
- Successfully verified connection to PostgreSQL server.