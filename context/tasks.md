# 📋 Task Roadmap

## Phase 1: Authentication & User Management (Complete ✅)
- [x] Install security packages (`passlib[bcrypt]`, `python-jose[cryptography]`).
- [x] Implement password hashing utility (`security.py`).
- [x] Write `/auth/register` and `/auth/login` FastAPI endpoints.
- [x] Implement `get_current_user` dependency and protected route pattern (`/users/me`).

## Phase 2: Dataset Ingestion (Partially Complete)
- [x] Ingest Dataset 1 (Perishable Goods / Expiry Prediction) into `product_catalog`.
- [ ] Ingest Dataset 2 (Grocery Store Sales — pricing data) — deferred, not a blocker.
- [ ] Ingest Dataset 3 (Dunnhumby — demographics/transactions/item metadata) — deferred, for budget & basket features later.

## Phase 3: Receipt OCR & AI Endpoint (Core Complete ✅)
- [x] Build `/receipts/upload` route accepting multipart image uploads.
- [x] Integrate Donut (donut-base-finetuned-cord-v2) vision-language pipeline for structured receipt extraction.
- [x] Match extracted item names against `product_catalog` for auto expiry-date prediction.
- [x] Ensure receipt/inventory endpoints use `get_current_user` so users only see their own data.
- [ ] Improve catalog matching from exact/substring to fuzzy matching (e.g. `rapidfuzz`) to handle OCR variants and non-English item names.
- [ ] Expand `product_catalog` coverage beyond the current generic Western dataset.

## Phase 4: Inventory Management (Core Complete ✅)
- [x] `GET /inventory` with filters: `storage_status`, `is_consumed`, `expiring_within_days`.
- [ ] `PATCH /inventory/{id}` to mark items as consumed / edit quantity, expiry, storage location.

## Phase 5: Flutter Application
- [ ] Clean standard counter code in `client_app`.
- [ ] Implement Authentication screens & API provider services.
- [ ] Build Inventory Dashboard and `fl_chart` analytics.