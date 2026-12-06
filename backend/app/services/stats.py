import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Expense


def monthly_totals(
    db: Session, user_id: int, start: datetime.date, end: datetime.date
) -> dict[str, dict[str, Decimal]]:
    stmt = (
        select(Expense.currency, Expense.category, func.sum(Expense.amount))
        .where(Expense.user_id == user_id)
        .where(Expense.date >= start, Expense.date < end)
        .group_by(Expense.currency, Expense.category)
        .order_by(Expense.currency, Expense.category)
    )

    totals: dict[str, dict[str, Decimal]] = {}
    for currency, category, total in db.execute(stmt).all():
        if currency not in totals:
            totals[currency] = {}
        totals[currency][category] = total
    return totals


def monthly_currency_totals(
    db: Session,
    user_id: int,
    start: datetime.date,
    end: datetime.date,
    category: str | None = None,
) -> dict[str, Decimal]:
    """One total per currency. Never one grand total: GBP and MYR don't add up."""
    stmt = (
        select(Expense.currency, func.sum(Expense.amount))
        .where(Expense.user_id == user_id)
        .where(Expense.date >= start, Expense.date < end)
        .group_by(Expense.currency)
        .order_by(Expense.currency)
    )
    if category is not None:
        stmt = stmt.where(Expense.category == category)
    return {currency: total for currency, total in db.execute(stmt).all()}


def daily_totals(
    db: Session,
    user_id: int,
    start: datetime.date,
    end: datetime.date,
    category: str | None = None,
) -> list[tuple[datetime.date, dict[str, Decimal]]]:
    """Each day with spending, newest first, with one total per currency that day.
    `category` narrows it the same way the Expenses list is narrowed."""
    stmt = (
        select(Expense.date, Expense.currency, func.sum(Expense.amount))
        .where(Expense.user_id == user_id)
        .where(Expense.date >= start, Expense.date < end)
        .group_by(Expense.date, Expense.currency)
        .order_by(Expense.date.desc(), Expense.currency)
    )
    if category is not None:
        stmt = stmt.where(Expense.category == category)

    days: list[tuple[datetime.date, dict[str, Decimal]]] = []
    for date, currency, total in db.execute(stmt).all():
        # Rows come sorted by date, so a new date starts a new day.
        if not days or days[-1][0] != date:
            days.append((date, {}))
        days[-1][1][currency] = total
    return days
