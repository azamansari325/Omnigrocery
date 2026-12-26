from datetime import date
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, extract

from .. import models, schemas
from ..database import get_db
from ..security import get_current_user

router = APIRouter(prefix="/budget", tags=["Budget"])

ALERT_WARNING_THRESHOLD = 0.8  # flag as "warning" once 80% of budget is used


def _get_or_create_budget(db: Session, user_id: int) -> models.Budget:
    budget = db.query(models.Budget).filter(models.Budget.user_id == user_id).first()
    if not budget:
        budget = models.Budget(user_id=user_id, monthly_limit=0.0)
        db.add(budget)
        db.commit()
        db.refresh(budget)
    return budget


def _current_month_spent(db: Session, user_id: int) -> float:
    today = date.today()

    receipt_total = (
        db.query(func.coalesce(func.sum(models.Receipt.total_amount), 0.0))
        .filter(
            models.Receipt.user_id == user_id,
            extract("year", models.Receipt.scanned_at) == today.year,
            extract("month", models.Receipt.scanned_at) == today.month,
        )
        .scalar()
    )

    # Items bought via the shopping list (no receipt_id) aren't covered by
    # receipt totals above -- count them separately so Budget reflects
    # ALL spending, not just receipt-scanned spending.
    direct_purchase_total = (
        db.query(func.coalesce(func.sum(models.InventoryItem.price * models.InventoryItem.quantity), 0.0))
        .filter(
            models.InventoryItem.user_id == user_id,
            models.InventoryItem.receipt_id.is_(None),
            extract("year", models.InventoryItem.purchase_date) == today.year,
            extract("month", models.InventoryItem.purchase_date) == today.month,
        )
        .scalar()
    )

    return float(receipt_total or 0.0) + float(direct_purchase_total or 0.0)


def _alert_level(spent: float, limit: float) -> str:
    if limit <= 0:
        return "safe"  # no budget set yet -- nothing to warn about
    ratio = spent / limit
    if ratio >= 1.0:
        return "exceeded"
    if ratio >= ALERT_WARNING_THRESHOLD:
        return "warning"
    return "safe"


def _build_response(budget: models.Budget, spent: float) -> schemas.BudgetResponse:
    remaining = budget.monthly_limit - spent
    percent_used = (spent / budget.monthly_limit * 100) if budget.monthly_limit > 0 else 0.0

    return schemas.BudgetResponse(
        monthly_limit=budget.monthly_limit,
        current_month_spent=round(spent, 2),
        remaining=round(remaining, 2),
        percent_used=round(percent_used, 1),
        alert_level=_alert_level(spent, budget.monthly_limit),
    )


@router.get("", response_model=schemas.BudgetResponse)
def get_budget(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    budget = _get_or_create_budget(db, current_user.id)
    spent = _current_month_spent(db, current_user.id)
    return _build_response(budget, spent)


@router.put("", response_model=schemas.BudgetResponse)
def set_budget(
    payload: schemas.BudgetUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    budget = _get_or_create_budget(db, current_user.id)
    budget.monthly_limit = payload.monthly_limit
    db.commit()
    db.refresh(budget)

    spent = _current_month_spent(db, current_user.id)
    return _build_response(budget, spent)


@router.get("/breakdown", response_model=schemas.BudgetBreakdownResponse)
def get_budget_breakdown(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    today = date.today()

    # Join inventory_items -> product_catalog on item_name to get each
    # item's category, scoped to items purchased this calendar month.
    # Items with no catalog match fall back to "Uncategorized".
    results = (
        db.query(
            func.coalesce(models.ProductCatalog.category, "Uncategorized").label("category"),
            func.sum(models.InventoryItem.price * models.InventoryItem.quantity).label("amount"),
        )
        .outerjoin(
            models.ProductCatalog,
            models.InventoryItem.item_name == models.ProductCatalog.clean_name,
        )
        .filter(
            models.InventoryItem.user_id == current_user.id,
            extract("year", models.InventoryItem.purchase_date) == today.year,
            extract("month", models.InventoryItem.purchase_date) == today.month,
        )
        .group_by("category")
        .order_by(func.sum(models.InventoryItem.price * models.InventoryItem.quantity).desc())
        .all()
    )

    categories = [
        schemas.CategorySpending(category=row.category, amount=round(float(row.amount or 0), 2))
        for row in results
    ]
    total = sum(c.amount for c in categories)

    return schemas.BudgetBreakdownResponse(
        period="month",
        total_spent=round(total, 2),
        categories=categories,
    )