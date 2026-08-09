# 🧠 AI Context Memory & Guidelines

## Core Principles for AI Collaborators
1. **Separation of Concerns:** Keep Pydantic schemas in `schemas.py`, ORM entities in `models.py`, database setup in `database.py`, and endpoint routes in dedicated route modules.
2. **Explicit Schemas:** Always return Pydantic response models on FastAPI endpoints rather than raw SQLAlchemy ORM entities.
3. **Paths:** Ensure references to Android SDK explicitly account for `C:\src\Android\sdk`.
4. **Dependency Injection for Auth:** Any endpoint needing to know "who is asking" should use `Depends(get_current_user)` from `security.py`, following the pattern in `routers/users.py`.
5. **Known Environment Quirk:** `bcrypt` must stay pinned to `4.0.1` for compatibility with the installed `passlib` version.
6. **OCR Architecture:** Receipt parsing uses Donut (`donut-base-finetuned-cord-v2`), an OCR-free vision-language model that outputs structured JSON directly from receipt images — not traditional Tesseract/EasyOCR + regex parsing. Model loads lazily on first request and is cached in memory afterward.
7. **Catalog Matching Limitation:** `product_catalog` is seeded from a generic Western/English dataset. Item-name matching in `receipts.py` is currently exact/substring-based, so non-English or abbreviated OCR output won't always match. This is a known, acceptable gap for v1 — flagged for future fuzzy-matching improvements.
8. **Current Focus:** Core backend loop is complete: register → login → upload receipt → auto-inventory creation → filtered inventory retrieval. Next steps: mark-as-consumed endpoint, Dataset 2/3 ingestion (deferred, non-blocking), and Flutter frontend integration.