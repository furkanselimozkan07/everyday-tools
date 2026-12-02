# pomodoro

Pomodoro timer, exam countdown and a daily study planner in one stdlib-only CLI
(Python 3.10+, no dependencies).

```bash
python -m pomodoro exam add "Calculus II" 2026-12-20 --difficulty 5
python -m pomodoro exam add "Fizik" 2026-12-28
python -m pomodoro exam list          # countdown for every exam
python -m pomodoro plan --per-day 6 --rest 6   # pomodoros per day/course, Sundays off
python -m pomodoro start --course "Calculus II" --cycles 4   # 25/5 timer, long break every 4th
python -m pomodoro stats              # total, last 7 days, streak, per course
```

## How the plan works
Each upcoming exam gets weight `difficulty / (days_left + 1)` every day, so harder and
closer exams get more pomodoros. The daily total is exactly `--per-day` (largest-remainder
rounding). Exams stop receiving sessions after their date; `--rest` skips weekdays (Mon=0).

## Notes
- Data lives in `~/.local/share/pomodoro/data.json` (override with `--data` or `$POMODORO_DATA`).
- Ctrl-C during `start` stops the timer; completed work minutes are still logged.
- Terminal bell rings at the end of each session.
- Technique: [Pomodoro Technique](https://en.wikipedia.org/wiki/Pomodoro_Technique).

Tests: `python -m pytest`
