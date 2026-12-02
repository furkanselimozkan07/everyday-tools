from datetime import date, timedelta

from pomodoro import store
from pomodoro.cli import main, run_timer
from pomodoro.core import (Exam, countdown_text, days_left, plan,
                           session_lengths, streak, totals)

T = date(2026, 12, 2)


def test_countdown():
    assert days_left(Exam("A", T + timedelta(days=5)), T) == 5
    assert "5 gün kaldı" in countdown_text(Exam("A", T + timedelta(days=5)), T)
    assert "BUGÜN" in countdown_text(Exam("A", T), T)
    assert "geçti" in countdown_text(Exam("A", T - timedelta(days=2)), T)


def test_plan_totals_and_ordering():
    ex = [Exam("Calc", T + timedelta(days=3), 5), Exam("Phys", T + timedelta(days=10), 3)]
    p = plan(ex, T, per_day=6)
    assert all(sum(v.values()) == 6 for v in p.values())
    assert max(p) == T + timedelta(days=9)  # day before the last exam
    assert "Calc" not in p[T + timedelta(days=4)]  # Calc exam already passed
    assert p[T]["Calc"] > p[T]["Phys"]  # harder + closer first


def test_plan_rest_days_and_past_exams():
    ex = [Exam("Old", T - timedelta(days=1)), Exam("X", T + timedelta(days=8))]
    p = plan(ex, T, per_day=4, rest_weekdays=[T.weekday()])
    assert T not in p and "Old" not in totals(p)
    assert plan([], T) == {}


def test_session_lengths():
    s = session_lengths(4, 25, 5, 15)
    assert s == [("work", 25), ("break", 5), ("work", 25), ("break", 5),
                 ("work", 25), ("break", 5), ("work", 25)]
    assert ("break", 15) in session_lengths(5, 25, 5, 15)


def test_streak():
    days = [T, T - timedelta(days=1), T - timedelta(days=2), T - timedelta(days=4)]
    assert streak(days, T) == 3
    assert streak(days[1:], T) == 2  # yesterday still counts
    assert streak([], T) == 0


def test_run_timer_interrupt():
    calls = []

    def tick(sec):
        calls.append(sec)
        if len(calls) == 3:
            raise KeyboardInterrupt

    out = []
    done = run_timer(session_lengths(3, 25, 5, 15), 25, tick, out.append)
    assert done == 25 and calls == [1500, 300, 1500]


def test_cli_roundtrip(tmp_path):
    f = str(tmp_path / "d.json")
    out = []
    run = lambda *a: main(["--data", f, *a], today=T, tick=lambda s: None, out=out.append)
    assert run("exam", "add", "Calculus", "2026-12-10", "--difficulty", "5") == 0
    assert run("exam", "add", "Physics", "bad") == 2
    assert run("exam", "list") == 0 and "8 gün kaldı" in out[-1]
    assert run("plan", "--days", "2") == 0
    assert any("Calculus" in line for line in out)
    assert run("start", "--course", "Calculus", "--cycles", "2") == 0
    assert store.load(tmp_path / "d.json")["sessions"][0]["minutes"] == 50
    assert run("stats") == 0 and "Seri: 1" in out[-2]
    assert run("exam", "rm", "Nope") == 1
    assert run("exam", "rm", "Calculus") == 0
    assert run("start", "--work", "0") == 2
