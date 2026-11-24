"""Validated data models for evaluations, chat state, and execution logs."""

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field


class Evaluation(BaseModel):
    """The critic's required structured output."""

    is_acceptable: bool
    feedback: str = Field(min_length=1)


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class AttemptLog(BaseModel):
    attempt_number: int = Field(ge=1, le=3)
    candidate_response: str
    evaluation_completed: bool
    evaluator_decision: bool | None = None
    feedback: str


class QuestionLog(BaseModel):
    scenario_id: str
    question: str
    status: Literal["approved", "attempts_exhausted", "technical_error"]
    attempts: list[AttemptLog]
    displayed_output: str
    expected_behavior: str | None = None
    matched_expected_behavior: bool | None = None
    error: str | None = None
    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class ProcessResult(BaseModel):
    status: Literal["approved", "attempts_exhausted", "technical_error"]
    displayed_response: str
    log: QuestionLog
