from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import CurrentUser
from app.config import get_settings
from app.db import get_db
from app.models import User
from app.routers.stats import parse_month
from app.schemas import UsageReport
from app.services.usage import usage_report

router = APIRouter(prefix="/admin", tags=["admin"])


def require_admin(user: CurrentUser) -> User:
    """Only the ADMIN_EMAIL account gets through. Everyone else gets the same
    404 as an address that doesn't exist, so the page doesn't reveal anything
    (like another user's expense)."""
    admin = get_settings().ADMIN_EMAIL
    if admin is None or user.email != admin.strip().lower():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not Found")
    return user


@router.get("/usage", dependencies=[Depends(require_admin)])
def usage(month: str, db: Annotated[Session, Depends(get_db)]) -> UsageReport:
    """What the AI cost this month: totals, then per route and per account."""
    return usage_report(db, parse_month(month))
