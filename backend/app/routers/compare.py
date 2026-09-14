from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..security import get_current_user
from ..services.price_comparator import build_comparison
from ..services.price_refresher import refresh_prices_for_user

router = APIRouter(prefix="/compare", tags=["Price Compare"])


@router.get("", response_model=schemas.CompareResponse)
def get_comparison(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Fast -- reads whatever is currently cached in scraped_prices. No scraping happens here."""
    result = build_comparison(db, current_user.id)
    return result


@router.post("/refresh")
def refresh_comparison(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    Triggers live scraping for the user's current shopping list items.
    SLOW -- expect 10 seconds to over a minute depending on list size,
    since this makes HTTP requests (Naheed) per item. Synchronous/blocking 
    for now; a background job queue (Celery/RQ) would be the right upgrade 
    if this needs to scale beyond a single-user FYP demo.
    """
    result = refresh_prices_for_user(db, current_user.id)
    return result