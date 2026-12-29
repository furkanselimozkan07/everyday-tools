# everyday-tools
Practical everyday tools for students: finance, study helpers, file and PDF utilities and more.
Each tool is self-contained in `tools/<name>/` (README, code, tests). See [ROADMAP.md](ROADMAP.md).

| Tool | Description | Status |
|------|-------------|--------|
| [expense-tracker](tools/expense-tracker) | SQLite-backed expense CLI with categories, monthly summaries, budgets and CSV export (₺) | v1 |
| [tcmb-rates](tools/tcmb-rates) | TCMB exchange-rate CLI: list, get, convert (Decimal, dated archive, offline cache) | v1 |
| [flashcards](tools/flashcards) | SM-2 spaced-repetition flashcards with CSV/Markdown deck import and interactive review | v1 |
| [pomodoro](tools/pomodoro) | Pomodoro timer, exam countdown and weighted daily study planner | v1 |
| [dup-finder](tools/dup-finder) | Duplicate file finder (size → partial hash → SHA-256) with safe dry-run delete / move | v1 |

## Development
```bash
cd tools/<name> && pip install pytest && python -m pytest
```
CI runs the tests of every tool. License: MIT.
