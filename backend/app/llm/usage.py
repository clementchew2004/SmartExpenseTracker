"""Saving each AI call's token counts, so /admin/usage can show what the app costs."""

from collections.abc import Callable

from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.models import LLMCall

# (model, input_tokens, output_tokens) -> None
UsageHook = Callable[[str, int, int], None]


def usage_recorder(engine: Engine, user_id: int, feature: str) -> UsageHook:
    """A hook that saves one llm_calls row per AI call.

    Each row is written in its OWN session and committed at once, not in the
    route's session: the call cost money even if the route fails afterwards
    (and rolls back), and committing here must not commit the route's
    half-finished work early.
    """

    def record(model: str, input_tokens: int, output_tokens: int) -> None:
        with Session(engine) as session:
            session.add(
                LLMCall(
                    user_id=user_id,
                    feature=feature,
                    model=model,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                )
            )
            session.commit()

    return record
