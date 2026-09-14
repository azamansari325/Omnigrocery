"""
app/services/price_refresher.py

Orchestrates running the scraper(s) against the current user's shopping
list and refreshing the scraped_prices cache. Triggered explicitly via
POST /compare/refresh -- never automatically, since scraping is slow.

Note: Pandamart was investigated and retired as a live scraper after
hitting persistent CAPTCHA/anti-bot protection even with stealth measures.
Only Naheed.pk is scraped live. Pandamart and Marhaba prices, if wanted,
are entered manually into scraped_prices with is_manual=True (see the
manual CSV import path) rather than scraped.

On each refresh, existing Naheed.pk rows are cleared and replaced with
fresh results. Manually-entered rows (is_manual=True) are never touched.
"""

import logging
from datetime import datetime
from sqlalchemy.orm import Session

from .. import models
from .scrapers.naheed_scraper import search_naheed

logger = logging.getLogger(__name__)

SCRAPED_STORES = ["Naheed.pk"]


def refresh_prices_for_user(db: Session, user_id: int) -> dict:
    shopping_items = (
        db.query(models.ShoppingListItem)
        .filter(
            models.ShoppingListItem.user_id == user_id,
            models.ShoppingListItem.is_purchased == False,  # noqa: E712
        )
        .all()
    )

    if not shopping_items:
        return {"scraped_count": 0, "message": "Shopping list is empty -- nothing to refresh."}

    db.query(models.ScrapedPrice).filter(
        models.ScrapedPrice.store_name.in_(SCRAPED_STORES),
        models.ScrapedPrice.is_manual == False,  # noqa: E712
    ).delete(synchronize_session=False)

    scraped_count = 0
    now = datetime.utcnow()

    for item in shopping_items:
        try:
            naheed_results = search_naheed(item.item_name)
        except Exception as e:
            logger.error("Naheed scrape failed for %r: %s", item.item_name, e)
            naheed_results = []

        for product in naheed_results:
            db.add(models.ScrapedPrice(
                store_name="Naheed.pk",
                product_name=product.name,
                price=product.price,
                source_url=product.url,
                is_manual=False,
                scraped_at=now,
            ))
            scraped_count += 1

    db.commit()
    return {
        "scraped_count": scraped_count,
        "message": f"Refreshed prices for {len(shopping_items)} shopping list items.",
    }