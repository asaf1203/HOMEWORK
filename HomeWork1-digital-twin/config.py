"""Application configuration and background-source loading."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


HOMEWORK_DIR = Path(__file__).resolve().parent
PERSON_DIR = HOMEWORK_DIR / "Person"


@dataclass(frozen=True)
class Settings:
    api_base_url: str
    api_key: str
    generator_model: str
    evaluator_model: str
    generator_temperature: float
    evaluator_temperature: float
    log_path: Path


def _env(name: str, default: str) -> str:
    return os.getenv(name) or default


def load_settings() -> Settings:
    load_dotenv(HOMEWORK_DIR / ".env")
    return Settings(
        api_base_url=_env("LLM_BASE_URL", "http://localhost:11434/v1"),
        api_key=_env("LLM_API_KEY", "ollama"),
        generator_model=_env("GENERATOR_MODEL", "gpt-oss:latest"),
        evaluator_model=_env("EVALUATOR_MODEL", "gpt-oss:latest"),
        generator_temperature=float(_env("GENERATOR_TEMPERATURE", "0.2")),
        evaluator_temperature=float(_env("EVALUATOR_TEMPERATURE", "0")),
        log_path=Path(
            _env(
                "EVALUATION_LOG_PATH",
                str(HOMEWORK_DIR / "results" / "evaluation_log.json"),
            )
        ),
    )


def load_background_sources() -> dict[str, str]:
    source_paths = {
        "LinkedIn-style professional profile": (
            PERSON_DIR / "Fictional_LinkedIn_Profile.txt"
        ),
        "Personal summary": PERSON_DIR / "Fictional_Personal_Summary.txt",
    }
    return {
        label: path.read_text(encoding="utf-8").strip()
        for label, path in source_paths.items()
    }


def format_sources(sources: dict[str, str]) -> str:
    return "\n\n".join(
        f"--- {label} ---\n{content}" for label, content in sources.items()
    )
