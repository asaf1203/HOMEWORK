"""Simple append-only JSON execution log."""

import json
from pathlib import Path
from threading import Lock

from models import QuestionLog


class JsonLogStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self._lock = Lock()

    def append(self, entry: QuestionLog) -> None:
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            existing: list[dict] = []
            if self.path.exists():
                loaded = json.loads(self.path.read_text(encoding="utf-8"))
                if not isinstance(loaded, list):
                    raise ValueError("Evaluation log root must be a JSON array.")
                existing = loaded
            existing.append(entry.model_dump(mode="json"))
            self.path.write_text(
                json.dumps(existing, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )

    def read(self) -> list[dict]:
        if not self.path.exists():
            return []
        loaded = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(loaded, list):
            raise ValueError("Evaluation log root must be a JSON array.")
        return loaded
