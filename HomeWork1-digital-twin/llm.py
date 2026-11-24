"""OpenAI-compatible model adapter for the Actor and Critic calls."""

import json
from typing import Any

from openai import OpenAI

from config import Settings, format_sources
from models import ChatMessage, Evaluation
from prompts import EVALUATOR_SYSTEM_PROMPT, GENERATOR_SYSTEM_PROMPT


def _format_history(history: list[ChatMessage]) -> str:
    if not history:
        return "(No previous approved conversation.)"
    role_names = {"user": "User", "assistant": "Assistant"}
    return "\n".join(
        f"{role_names[item.role]}: {item.content}" for item in history
    )


class OpenAICompatibleLLM:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client = OpenAI(
            base_url=settings.api_base_url,
            api_key=settings.api_key,
        )

    def generate(
        self,
        *,
        question: str,
        sources: dict[str, str],
        history: list[ChatMessage],
        rejected_response: str | None,
        feedback: str | None,
    ) -> str:
        revision = ""
        if rejected_response is not None and feedback is not None:
            revision = (
                "\n\nREJECTED DRAFT:\n"
                f"{rejected_response}\n\nCRITIC FEEDBACK:\n{feedback}\n"
                "Write a corrected replacement that addresses this feedback."
            )
        user_message = (
            f"BACKGROUND SOURCES:\n{format_sources(sources)}\n\n"
            f"APPROVED CONVERSATION HISTORY:\n{_format_history(history)}\n\n"
            f"CURRENT USER QUESTION:\n{question}{revision}"
        )
        response = self.client.chat.completions.create(
            model=self.settings.generator_model,
            temperature=self.settings.generator_temperature,
            messages=[
                {"role": "system", "content": GENERATOR_SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
        )
        content = response.choices[0].message.content
        if not content or not content.strip():
            raise RuntimeError("Generator returned an empty response.")
        return content.strip()

    def evaluate_raw(
        self,
        *,
        question: str,
        candidate: str,
        sources: dict[str, str],
        history: list[ChatMessage],
    ) -> str:
        schema = Evaluation.model_json_schema()
        user_message = (
            f"BACKGROUND SOURCES:\n{format_sources(sources)}\n\n"
            f"APPROVED CONVERSATION HISTORY:\n{_format_history(history)}\n\n"
            f"USER QUESTION:\n{question}\n\n"
            f"CANDIDATE RESPONSE:\n{candidate}\n\n"
            f"REQUIRED JSON SCHEMA:\n{json.dumps(schema, ensure_ascii=False)}"
        )
        response = self.client.chat.completions.create(
            model=self.settings.evaluator_model,
            temperature=self.settings.evaluator_temperature,
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "evaluation",
                    "strict": True,
                    "schema": schema,
                },
            },
            messages=[
                {"role": "system", "content": EVALUATOR_SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
        )
        content: Any = response.choices[0].message.content
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("Evaluator returned an empty response.")
        return content.strip()
