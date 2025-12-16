# Habit Tracker (Python • OOP + FP • SQLite • CLI + Menu)

Track daily/weekly habits, check them off once per period, and see your longest streaks.  
This project satisfies the course requirements: OOP (Habit class), FP analytics (pure functions), persistence (SQLite), CLI (plus a friendly interactive menu), 5 predefined habits with 4 weeks of data, and a unit test suite.

---

## Features

- Add, edit (name/category/frequency/duration), delete habits  
- Two periodicities: **daily** and **weekly**
- Check off **once per period** (duplicate attempts get a clear, friendly message)
- Analytics:
  - list all habits
  - list by periodicity
  - longest streak per habit
  - longest streak overall
- **Seed command**: 5 predefined habits (3 daily, 2 weekly) with **4 weeks** of example check-offs
- SQLite persistence (single `.db` file, schema auto-created)
- Tests with **pytest** (storage CRUD, FK cascade, streak logic, seeding, CLI)

---

## Requirements

- **Python 3.7+** (tested up to 3.13)
- No third-party runtime dependencies (menu & CLI use the standard library)
- Optional (for tests): `pytest`

---

## Installation

```bash
# in your project folder
python -m venv .venv

# Windows (PowerShell)
. .venv\Scripts\Activate.ps1

# macOS/Linux
# source .venv/bin/activate

# optional: for tests
pip install pytest
Suggested .gitignore:

gitignore

__pycache__/
*.pyc
.venv/
*.db
.pytest_cache/

## Quick Start

# Option A — Interactive Menu (recommended)

python -m habit_tracker.main menu

You’ll see a welcome splash and a numbered menu:

8 → load demo data (5 habits, 4 weeks)

1 → add a habit

3 → check off a habit

5 → analytics

9 → exit

# Option B — Direct CLI commands

# load demo data
python -m habit_tracker.main seed

# list habits (all / filtered)
python -m habit_tracker.main list
python -m habit_tracker.main list --period daily
python -m habit_tracker.main list --period weekly

# add a habit
python -m habit_tracker.main add --name "Drink water" --category health --period daily --duration 8w

# check off (now or at a specific time)
python -m habit_tracker.main checkoff --name "Drink water"
python -m habit_tracker.main checkoff --name "Drink water" --at 2025-01-02T08:00

# show check-off history
python -m habit_tracker.main history --name "Drink water"

# analytics
python -m habit_tracker.main analyze list
python -m habit_tracker.main analyze list-by-period --period weekly
python -m habit_tracker.main analyze longest-one --name "Drink water"
python -m habit_tracker.main analyze longest-overall

# edit / delete
python -m habit_tracker.main edit --name "Drink water" --field category --value wellness
python -m habit_tracker.main edit --name "Drink water" --field name --value "Hydrate"
python -m habit_tracker.main delete --name "Hydrate"
Duplicate check-off message:
If you try to check off more than once in the same period, you’ll see:
“You have already checked off ‘X’ today/this week. Please try again tomorrow/next week.”

## Data Model (SQLite)

habits

name TEXT PRIMARY KEY

category TEXT NOT NULL

frequency TEXT NOT NULL CHECK (frequency IN ('daily','weekly'))

duration TEXT NOT NULL (free-form label, e.g., 8w)

created_at TEXT NOT NULL (ISO)

archived INTEGER NOT NULL DEFAULT 0

checkoffs

id TEXT PRIMARY KEY (e.g., HabitName:2025-01-02T08:00:00)

habit_name TEXT NOT NULL REFERENCES habits(name) ON DELETE CASCADE ON UPDATE CASCADE

ts TEXT NOT NULL (ISO)

period_key TEXT NOT NULL (e.g., YYYY-M-D for daily, ISOYEAR-ISOWEEK-0 for weekly)

UNIQUE(habit_name, period_key) → one check-off per period

Foreign keys are enabled on every connection.

## Architecture

OOP: models.py — Habit dataclass (name, category, frequency, duration, created_at, archived)

Persistence: storage.py — SQLite CRUD; enforces one check-off per period; cascades updates/deletes

FP analytics: analytics_fp.py — pure functions (no I/O) for period mapping & streaks

CLI + Menu: main.py (CLI) and ui.py (interactive menu)

Seeding: use_cases.py — idempotent seed of 5 demo habits + 4 weeks of data

habit_tracker/
  __init__.py
  models.py            # Habit (OOP)
  storage.py           # SQLite repo (CRUD, FK cascade, unique per period)
  analytics_fp.py      # pure functions (FP) for streaks & listings
  use_cases.py         # predefined habits & seed
  ui.py                # interactive menu (TUI)
  main.py              # CLI entry point

tests/
  conftest.py
  test_analytics_fp.py
  test_storage.py
  test_seed.py
  test_cli.py

## Tests

# from project root, with venv active
python -m pytest -q
Covers:

FP streak logic (daily/weekly incl. ISO week rollover)

Storage CRUD, ON UPDATE/DELETE CASCADE, one check-off per period

Seeding (5 habits + 4 weeks, idempotent on re-run)

CLI flows (add/list, duplicate check-off message)

## Troubleshooting

ImportError: No module named habit_tracker (in tests)
Run tests with the venv’s interpreter:

python -m pytest -q
The suite includes tests/conftest.py to add the project root to sys.path.

Seeding twice errors / duplicates
Seeding is idempotent; if you hit a duplicate period, it’s skipped.
To reset demo data entirely, delete habits.db and run seed again.

Duplicate check-off
You can only check off once per period. Try again tomorrow (daily) or next week (weekly).

## Why SQLite?

Single-file, serverless, ACID transactions

Constraints guarantee integrity (e.g., one check-off per period)

Fast and simple to ship/run anywhere with Python

