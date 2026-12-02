"""Monthly AI usage: token sums from SQL, dollars from the price table below."""

import datetime
from decimal import Decimal

from sqlalchemy import ColumnElement, func, literal, select
from sqlalchemy.orm import Session

from app.models import LLMCall, User
from app.schemas import UsageLine, UsageReport

# US dollars per MILLION tokens: (input, output). From OpenAI's pricing page;
# when it changes, edit this line and every month is re-priced.
PRICES = {"gpt-4o-mini": (Decimal("0.15"), Decimal("0.60"))}
MILLION = Decimal(1_000_000)


def cost_usd(model: str, input_tokens: int, output_tokens: int) -> Decimal | None:
    if model not in PRICES:
        return None
    per_input, per_output = PRICES[model]
    cost = (input_tokens * per_input + output_tokens * per_output) / MILLION
    return cost.quantize(Decimal("0.0001"))  # hundredths of a cent


def lines(
    db: Session,
    name: ColumnElement[str],
    start: datetime.datetime,
    end: datetime.datetime,
) -> list[UsageLine]:
    """Calls and tokens per (name, model) in [start, end), most expensive first."""
    stmt = (
        select(
            name,
            LLMCall.model,
            func.count(),
            func.sum(LLMCall.input_tokens),
            func.sum(LLMCall.output_tokens),
        )
        .select_from(LLMCall)
        .outerjoin(User, User.id == LLMCall.user_id)  # for the email; none if deleted
        .where(LLMCall.created_at >= start, LLMCall.created_at < end)
        .group_by(name, LLMCall.model)
    )
    result = [
        UsageLine(
            name=row_name,
            model=model,
            calls=calls,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost_usd=cost_usd(model, input_tokens, output_tokens),
        )
        for row_name, model, calls, input_tokens, output_tokens in db.execute(stmt)
    ]
    return sorted(result, key=lambda line: (-(line.cost_usd or 0), line.name))


def usage_report(db: Session, month_start: datetime.date) -> UsageReport:
    # The month in UTC, the time zone created_at is compared in.
    start = datetime.datetime.combine(month_start, datetime.time(), datetime.UTC)
    next_month = (month_start + datetime.timedelta(days=32)).replace(day=1)
    end = datetime.datetime.combine(next_month, datetime.time(), datetime.UTC)

    totals = lines(db, literal("total"), start, end)  # one line per model
    return UsageReport(
        month=month_start.strftime("%Y-%m"),
        calls=sum(line.calls for line in totals),
        input_tokens=sum(line.input_tokens for line in totals),
        output_tokens=sum(line.output_tokens for line in totals),
        cost_usd=sum((line.cost_usd or Decimal(0) for line in totals), Decimal(0)),
        unpriced_models=[line.model for line in totals if line.cost_usd is None],
        by_feature=lines(db, LLMCall.feature, start, end),
        by_user=lines(db, func.coalesce(User.email, "deleted account"), start, end),
    )
