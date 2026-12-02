"""Pure logic: exam countdown, study-plan distribution, session stats."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Iterable


@dataclass(frozen=True)
class Exam:
    course: str
    day: date
    difficulty: int = 3  # 1 (easy) .. 5 (hard)


def days_left(exam: Exam, today: date) -> int:
    return (exam.day - today).days


def countdown_text(exam: Exam, today: date) -> str:
    n = days_left(exam, today)
    if n < 0:
        return f"{exam.course}: {-n} gün önce geçti / passed {-n} day(s) ago"
    if n == 0:
        return f"{exam.course}: BUGÜN / TODAY"
    return f"{exam.course}: {n} gün kaldı / {n} day(s) left"


def plan(exams: Iterable[Exam], today: date, per_day: int = 6,
         rest_weekdays: Iterable[int] = ()) -> dict[date, dict[str, int]]:
    """Distribute `per_day` pomodoros on each study day among upcoming exams.

    Each exam gets weight = difficulty / (days_left + 1): harder and closer
    exams get more. Study days are today .. day before the last exam; an exam
    only receives pomodoros on days before its date. Largest-remainder
    rounding keeps the daily total exactly `per_day`.
    Weekdays in `rest_weekdays` (Mon=0) get no sessions.
    """
    upcoming = sorted((e for e in exams if e.day > today), key=lambda e: e.day)
    rest = set(rest_weekdays)
    result: dict[date, dict[str, int]] = {}
    if not upcoming or per_day <= 0:
        return result
    last = upcoming[-1].day
    d = today
    while d < last:
        if d.weekday() not in rest:
            active = [e for e in upcoming if e.day > d]
            weights = {e.course: e.difficulty / (days_left(e, d) + 1) for e in active}
            alloc = _apportion(weights, per_day)
            alloc = {k: v for k, v in alloc.items() if v}
            if alloc:
                result[d] = alloc
        d += timedelta(days=1)
    return result


def _apportion(weights: dict[str, float], total: int) -> dict[str, int]:
    s = sum(weights.values())
    raw = {k: w / s * total for k, w in weights.items()}
    out = {k: int(v) for k, v in raw.items()}
    left = total - sum(out.values())
    for k in sorted(raw, key=lambda k: (raw[k] - out[k], weights[k]), reverse=True)[:left]:
        out[k] += 1
    return out


def totals(p: dict[date, dict[str, int]]) -> dict[str, int]:
    t: dict[str, int] = {}
    for day in p.values():
        for c, n in day.items():
            t[c] = t.get(c, 0) + n
    return t


def session_lengths(cycle: int, work: int, short: int, long: int,
                    every: int = 4) -> list[tuple[str, int]]:
    """Return `cycle` work sessions with breaks: [('work',25),('break',5),...].
    A long break replaces the short one after every `every`-th work session;
    no break follows the last session."""
    out: list[tuple[str, int]] = []
    for i in range(1, cycle + 1):
        out.append(("work", work))
        if i < cycle:
            out.append(("break", long if i % every == 0 else short))
    return out


def streak(days: Iterable[date], today: date) -> int:
    """Consecutive days with a session ending today (or yesterday)."""
    s = set(days)
    d = today if today in s else today - timedelta(days=1)
    n = 0
    while d in s:
        n += 1
        d -= timedelta(days=1)
    return n


def fmt_minutes(m: int) -> str:
    h, mm = divmod(m, 60)
    return f"{h}s {mm}dk" if h else f"{mm}dk"
