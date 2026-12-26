"""
app/services/scheduled_jobs.py

Background jobs run periodically via APScheduler (see main.py). Each job
opens its own DB session since it runs outside the normal request cycle.
"""

from datetime import date, timedelta
import logging

from ..database import SessionLocal
from .. import models
from .notification_service import send_to_user
from ..routers.budget import _current_month_spent, _alert_level

logger = logging.getLogger(__name__)

EXPIRY_WARNING_DAYS = 2


def check_expiring_items():
    """Notifies each user once per item about to expire within EXPIRY_WARNING_DAYS."""
    db = SessionLocal()
    try:
        cutoff = date.today() + timedelta(days=EXPIRY_WARNING_DAYS)

        items = (
            db.query(models.InventoryItem)
            .filter(
                models.InventoryItem.is_consumed == False,  # noqa: E712
                models.InventoryItem.expiry_notified == False,  # noqa: E712
                models.InventoryItem.expiry_date.isnot(None),
                models.InventoryItem.expiry_date <= cutoff,
            )
            .all()
        )

        by_user: dict[int, list] = {}
        for item in items:
            by_user.setdefault(item.user_id, []).append(item)

        for user_id, user_items in by_user.items():
            names = ", ".join(i.item_name for i in user_items[:3])
            extra = f" and {len(user_items) - 3} more" if len(user_items) > 3 else ""
            body = f"{names}{extra} expiring soon. Check your inventory."

            send_to_user(db, user_id, "Items expiring soon", body)

            for item in user_items:
                item.expiry_notified = True

        db.commit()
        logger.info(f"check_expiring_items: notified {len(by_user)} users about {len(items)} items")
    finally:
        db.close()


def check_budget_alerts():
    """Notifies each user once when their spending crosses into 'warning' or
    'exceeded' -- won't re-notify for the same level repeatedly, but will
    notify again if they cross from warning into exceeded, or reset next
    month once spending naturally drops back to 'safe'."""
    db = SessionLocal()
    try:
        budgets = db.query(models.Budget).filter(models.Budget.monthly_limit > 0).all()

        notified_count = 0
        for budget in budgets:
            spent = _current_month_spent(db, budget.user_id)
            current_level = _alert_level(spent, budget.monthly_limit)

            if current_level in ("warning", "exceeded") and current_level != budget.last_notified_alert_level:
                if current_level == "exceeded":
                    body = f"You've exceeded your monthly budget of PKR {budget.monthly_limit:.0f}."
                else:
                    body = f"You're approaching your monthly budget of PKR {budget.monthly_limit:.0f}."

                send_to_user(db, budget.user_id, "Budget Alert", body)
                budget.last_notified_alert_level = current_level
                notified_count += 1

        db.commit()
        logger.info(f"check_budget_alerts: notified {notified_count} users")
    finally:
        db.close()