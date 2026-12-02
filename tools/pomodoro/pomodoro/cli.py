"""python -m pomodoro {start,exam,plan,stats}"""
from __future__ import annotations

import argparse
import sys
import time
from datetime import date, datetime
from pathlib import Path

from . import store
from .core import (Exam, countdown_text, fmt_minutes, plan, session_lengths,
                   streak, totals)

DAYS = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="pomodoro", description="Pomodoro timer + exam planner.")
    p.add_argument("--data", help="data file (default $POMODORO_DATA or ~/.local/share/pomodoro/data.json)")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start", help="run pomodoro cycles")
    s.add_argument("--course", help="course you are studying (logged)")
    s.add_argument("--work", type=int, default=25)
    s.add_argument("--short", type=int, default=5)
    s.add_argument("--long", type=int, default=15)
    s.add_argument("--cycles", type=int, default=4, help="work sessions to run")
    e = sub.add_parser("exam", help="manage exams")
    es = e.add_subparsers(dest="action", required=True)
    ea = es.add_parser("add")
    ea.add_argument("course")
    ea.add_argument("date", help="YYYY-MM-DD")
    ea.add_argument("--difficulty", type=int, choices=range(1, 6), default=3)
    es.add_parser("list")
    er = es.add_parser("rm")
    er.add_argument("course")
    pl = sub.add_parser("plan", help="daily pomodoro plan up to the exams")
    pl.add_argument("--per-day", type=int, default=6)
    pl.add_argument("--rest", default="", help="rest weekdays, e.g. 6 for Sunday (Mon=0)")
    pl.add_argument("--days", type=int, default=7, help="days to print")
    sub.add_parser("stats", help="study time and streak")
    return p


def run_timer(sessions, work_minutes, tick=time.sleep, out=print, bell=lambda: None) -> int:
    """Run sessions; return number of work minutes completed. Ctrl-C stops early."""
    done = 0
    try:
        for kind, mins in sessions:
            out(f"{'📚 Çalışma' if kind == 'work' else '☕ Mola'}: {mins} dk")
            tick(mins * 60)
            bell()
            if kind == "work":
                done += mins
    except KeyboardInterrupt:
        out("\nDurduruldu / stopped.")
    return done


def main(argv=None, today: date | None = None, tick=time.sleep, out=print) -> int:
    args = build_parser().parse_args(argv)
    today = today or date.today()
    path = Path(args.data) if args.data else store.default_path()
    data = store.load(path)

    if args.cmd == "start":
        if min(args.work, args.short, args.long, args.cycles) < 1:
            out("All durations and cycles must be >= 1")
            return 2
        sessions = session_lengths(args.cycles, args.work, args.short, args.long)
        mins = run_timer(sessions, args.work, tick, out, bell=lambda: sys.stdout.write("\a"))
        if mins:
            store.log_session(data, today, mins, args.course)
            store.save(path, data)
        out(f"Kaydedildi: {fmt_minutes(mins)}")
        return 0

    if args.cmd == "exam":
        if args.action == "add":
            try:
                day = date.fromisoformat(args.date)
            except ValueError:
                out(f"Invalid date: {args.date} (use YYYY-MM-DD)")
                return 2
            store.add_exam(data, Exam(args.course, day, args.difficulty))
            store.save(path, data)
            out(f"Added: {args.course} on {day}")
        elif args.action == "rm":
            if not store.remove_exam(data, args.course):
                out(f"No such exam: {args.course}")
                return 1
            store.save(path, data)
            out(f"Removed {args.course}")
        else:
            ex = store.exams(data)
            for e in ex:
                out(f"{e.day} ★{e.difficulty}  {countdown_text(e, today)}")
            if not ex:
                out("No exams. Add one: pomodoro exam add 'Calculus' 2026-12-20")
        return 0

    if args.cmd == "plan":
        try:
            rest = [int(x) for x in args.rest.split(",") if x != ""]
        except ValueError:
            out("--rest must be comma-separated weekday numbers (Mon=0)")
            return 2
        p = plan(store.exams(data), today, args.per_day, rest)
        if not p:
            out("Nothing to plan (no upcoming exams).")
            return 0
        for day in sorted(p)[: args.days]:
            parts = ", ".join(f"{c} ×{n}" for c, n in sorted(p[day].items()))
            out(f"{day} {DAYS[day.weekday()]}  {parts}")
        out("\nToplam / total: " + ", ".join(f"{c} {n}🍅" for c, n in sorted(totals(p).items())))
        return 0

    if args.cmd == "stats":
        s = data["sessions"]
        total = sum(x["minutes"] for x in s)
        week = sum(x["minutes"] for x in s
                   if (today - date.fromisoformat(x["day"])).days < 7)
        out(f"Toplam: {fmt_minutes(total)} | Son 7 gün: {fmt_minutes(week)} | "
            f"Seri: {streak((date.fromisoformat(x['day']) for x in s), today)} gün")
        by: dict[str, int] = {}
        for x in s:
            by[x["course"] or "-"] = by.get(x["course"] or "-", 0) + x["minutes"]
        for c, m in sorted(by.items(), key=lambda kv: -kv[1]):
            out(f"  {c:<20}{fmt_minutes(m)}")
        return 0
    return 2
