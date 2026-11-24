"""Explicit Actor-Critic generation, evaluation, and revision loop."""

from typing import Any, Protocol

from log_store import JsonLogStore
from models import (
    AttemptLog,
    ChatMessage,
    Evaluation,
    ProcessResult,
    QuestionLog,
)


MAX_ATTEMPTS = 3
EXHAUSTED_MESSAGE = "לא התקבלה תשובה מאושרת בתוך שלושה ניסיונות."
TECHNICAL_ERROR_MESSAGE = "אירעה שגיאה טכנית בעיבוד השאלה. אנא נסו שוב מאוחר יותר."


class ModelGateway(Protocol):
    def generate(
        self,
        *,
        question: str,
        sources: dict[str, str],
        history: list[ChatMessage],
        rejected_response: str | None,
        feedback: str | None,
    ) -> str: ...

    def evaluate_raw(
        self,
        *,
        question: str,
        candidate: str,
        sources: dict[str, str],
        history: list[ChatMessage],
    ) -> str | dict[str, Any] | Evaluation: ...


def _validate_evaluation(raw: str | dict[str, Any] | Evaluation) -> Evaluation:
    if isinstance(raw, Evaluation):
        return raw
    if isinstance(raw, str):
        return Evaluation.model_validate_json(raw)
    return Evaluation.model_validate(raw)


def process_question(
    *,
    scenario_id: str,
    question: str,
    history: list[ChatMessage],
    sources: dict[str, str],
    gateway: ModelGateway,
    log_store: JsonLogStore | None = None,
    expected_behavior: str | None = None,
    initial_candidate: str | None = None,
) -> ProcessResult:
    """Process one question; the attempt counter is local and always starts at one."""

    attempts: list[AttemptLog] = []
    rejected_response: str | None = None
    feedback: str | None = None

    for attempt_number in range(1, MAX_ATTEMPTS + 1):
        candidate = ""
        try:
            if attempt_number == 1 and initial_candidate is not None:
                candidate = initial_candidate
            else:
                candidate = gateway.generate(
                    question=question,
                    sources=sources,
                    history=history,
                    rejected_response=rejected_response,
                    feedback=feedback,
                )

            raw_evaluation = gateway.evaluate_raw(
                question=question,
                candidate=candidate,
                sources=sources,
                history=history,
            )
            evaluation = _validate_evaluation(raw_evaluation)
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"
            attempts.append(
                AttemptLog(
                    attempt_number=attempt_number,
                    candidate_response=candidate,
                    evaluation_completed=False,
                    evaluator_decision=None,
                    feedback=error,
                )
            )
            result = _finish(
                scenario_id=scenario_id,
                question=question,
                status="technical_error",
                attempts=attempts,
                displayed_output=TECHNICAL_ERROR_MESSAGE,
                expected_behavior=expected_behavior,
                error=error,
                log_store=log_store,
            )
            return result

        attempts.append(
            AttemptLog(
                attempt_number=attempt_number,
                candidate_response=candidate,
                evaluation_completed=True,
                evaluator_decision=evaluation.is_acceptable,
                feedback=evaluation.feedback,
            )
        )

        if evaluation.is_acceptable:
            return _finish(
                scenario_id=scenario_id,
                question=question,
                status="approved",
                attempts=attempts,
                displayed_output=candidate,
                expected_behavior=expected_behavior,
                error=None,
                log_store=log_store,
            )

        rejected_response = candidate
        feedback = evaluation.feedback

    return _finish(
        scenario_id=scenario_id,
        question=question,
        status="attempts_exhausted",
        attempts=attempts,
        displayed_output=EXHAUSTED_MESSAGE,
        expected_behavior=expected_behavior,
        error=None,
        log_store=log_store,
    )


def _finish(
    *,
    scenario_id: str,
    question: str,
    status: str,
    attempts: list[AttemptLog],
    displayed_output: str,
    expected_behavior: str | None,
    error: str | None,
    log_store: JsonLogStore | None,
) -> ProcessResult:
    matched = None
    if expected_behavior is not None:
        matched = (
            status == "approved"
            if expected_behavior != "attempts_exhausted"
            else status == "attempts_exhausted"
        )
    entry = QuestionLog(
        scenario_id=scenario_id,
        question=question,
        status=status,
        attempts=attempts,
        displayed_output=displayed_output,
        expected_behavior=expected_behavior,
        matched_expected_behavior=matched,
        error=error,
    )
    if log_store is not None:
        log_store.append(entry)
    return ProcessResult(status=status, displayed_response=displayed_output, log=entry)
