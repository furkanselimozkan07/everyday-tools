# Roadmap

## Vision
A collection of small, dependency-light command-line tools that a Turkish
university student actually uses day to day: money, studying, files and PDFs.
Every tool lives in `tools/<name>/` with its own README, code, tests and
examples, and is finished to a usable v1 before the next one starts.

## Backlog
- [x] Tool 1: `expense-tracker` v1 (add / list / summary / budget / CSV export)
- [ ] expense-tracker: CSV import (bank statement) and recurring expenses
- [x] Tool 2: `tcmb-rates` – TCMB exchange-rate CLI (today.xml parser, converter, cache)
- [x] Tool 3: `flashcards` – spaced-repetition (SM-2) flashcard CLI with CSV/Markdown decks
- [x] Tool 4: `pomodoro` – Pomodoro timer + study planner with exam countdown
- [x] Tool 5: `dup-finder` – duplicate file finder (size → hash) with safe dry-run delete
- [ ] Tool 6: `photo-organizer` – sort photos by EXIF/mtime date into folders
- [ ] Tool 7: `pdf-summarizer` – lecture PDF summarizer using local Ollama
- [ ] Tool 8: `habit-tracker` – streaks and weekly report
- [ ] Tool 9: `receipt-ocr` – receipt image → CSV (pytesseract, Turkish)
- [ ] Tool 10: `remind` – calendar/reminder CLI with .ics export
- [ ] Tool 11: `pdf-tools` – merge, split, extract pages
- [ ] Tool 12: `gpa-calculator` – Turkish 4.0 / 100 scale GPA & what-if calculator

## Changelog
- 2026-12-29 – `dup-finder` v1: size → partial-hash → SHA-256 duplicate detection, keep policies, dry-run delete / move-to, JSON output.
- 2026-12-02 – `pomodoro` v1: Pomodoro timer with long breaks, exam countdown, weighted daily study plan, stats/streak.
- 2026-11-25 – `flashcards` v1: SM-2 scheduling, CSV/Markdown deck import, SQLite store, interactive review, stats.
- 2026-11-12 – `tcmb-rates` v1: list/get/convert, dated archive with weekend fallback, offline cache.
- 2026-11-11 – Project scaffold (LICENSE, CI, ROADMAP) and `expense-tracker` v1.
