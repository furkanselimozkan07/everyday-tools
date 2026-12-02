"""JSON persistence for exams and finished sessions."""
from __future__ import annotations

import json
import os
from datetime import date
from pathlib import Path

from .core import Exam


def default_path() -> Path:
    env = os.environ.get("POMODORO_DATA")
    return Path(env) if env else Path.home() / ".local/share/pomodoro/data.json"


def load(path: Path) -> dict:
    if not path.exists():
        return {"exams": [], "sessions": []}
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def exams(data: dict) -> list[Exam]:
    return sorted((Exam(e["course"], date.fromisoformat(e["day"]), e.get("difficulty", 3))
                   for e in data["exams"]), key=lambda e: e.day)


def add_exam(data: dict, exam: Exam) -> None:
    data["exams"] = [e for e in data["exams"] if e["course"] != exam.course]
    data["exams"].append({"course": exam.course, "day": exam.day.isoformat(),
                          "difficulty": exam.difficulty})


def remove_exam(data: dict, course: str) -> bool:
    n = len(data["exams"])
    data["exams"] = [e for e in data["exams"] if e["course"] != course]
    return len(data["exams"]) < n


def log_session(data: dict, day: date, minutes: int, course: str | None) -> None:
    data["sessions"].append({"day": day.isoformat(), "minutes": minutes, "course": course})
