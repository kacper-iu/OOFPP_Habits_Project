"""Command-line entry point for the Habit Tracker.

Provides:
- add/list/edit/delete habits
- checkoff and history
- analytics (list, list-by-period, longest-for-one, longest-overall)
- seed (demo data)
- menu (interactive TUI)
"""

import argparse
import sqlite3
from datetime import datetime
from .storage import Storage
from .analytics_fp import list_all, list_by_periodicity, longest_streak, longest_overall
from .use_cases import PredefinedHabits
from .ui import run_menu

def cmd_add(args):
    """CLI: Add a new habit."""
    st = Storage(args.db)
    st.add_habit(
        name=args.name,
        category=args.category,
        frequency=args.period,
        duration=args.duration,
        created_at=datetime.now(),
    )
    print(f"Added habit: {args.name} ({args.period})")

def cmd_list(args):
    """CLI: List habits, optionally filtered by period."""
    st = Storage(args.db)
    habits = st.list_habits()
    if args.period:
        habits = [h for h in habits if h.frequency == args.period]
    if not habits:
        print("(no habits yet)")
        return
    for h in habits:
        print(f"- {h.name} [{h.frequency}] ({h.category}) — started {h.created_at.date()}")

def cmd_checkoff(args):
    """CLI: Mark a check-off for a habit (one per period)."""
    st = Storage(args.db)
    h = st.get_habit(args.name)
    if not h:
        print("Habit not found")
        return

    ts = datetime.fromisoformat(args.at) if args.at else datetime.now()
    try:
        st.add_checkoff(h.name, ts)
        print(f"Checked off: {h.name} at {ts.isoformat(timespec='minutes')}")
    except sqlite3.IntegrityError:
        # Friendly, period-aware message
        if args.at:
            when_text = "that day" if h.frequency == "daily" else "that week"
            next_text = "the next day" if h.frequency == "daily" else "the next week"
        else:
            when_text = "today" if h.frequency == "daily" else "this week"
            next_text = "tomorrow" if h.frequency == "daily" else "next week"
        print(f"You have already checked off '{h.name}' {when_text}. Please try again {next_text}.")
    except Exception as e:
        raise

def cmd_history(args):
    """CLI: Print all check-off timestamps for a habit."""
    st = Storage(args.db)
    if not st.get_habit(args.name):
        print("Habit not found")
        return
    checks = st.list_checkoffs(args.name)
    if not checks:
        print("(no check-offs yet)")
        return
    for ts in checks:
        print(ts)

def cmd_analyze(args):
    """CLI: Analytics helpers (lists and streaks)."""
    st = Storage(args.db)
    habits, checks_by_habit = st.snapshot()

    if args.kind == "list":
        for h in list_all(habits):
            print(f"- {h.name} [{h.frequency}]")
        return

    if args.kind == "list-by-period":
        for h in list_by_periodicity(habits, args.period):
            print(f"- {h.name} [{h.frequency}]")
        return

    if args.kind == "longest-one":
        h = st.get_habit(args.name)
        if not h:
            print("Habit not found")
            return
        streak = longest_streak(checks_by_habit.get(h.name, []), h.frequency)
        print(f"Longest for '{h.name}': {streak}")
        return

    if args.kind == "longest-overall":
        name, streak = longest_overall(habits, checks_by_habit)
        print(f"Longest overall: {name} — {streak}")
        return

def cmd_seed(args):
    """CLI: Load five predefined demo habits and four weeks of data."""
    PredefinedHabits().report_predefined_habits(file_db=args.db)
    print("Seeded 5 habits with 4 weeks of check-offs.")

def cmd_edit(args):
    """CLI: Edit a single field on a habit."""
    st = Storage(args.db)
    try:
        st.edit_habit(args.name, args.field, args.value)
        print(f"Edited {args.field} for habit: {args.name}")
    except ValueError as e:
        print(str(e))

def cmd_delete(args):
    """CLI: Delete a habit and its history."""
    st = Storage(args.db)
    st.delete_habit(args.name)
    print(f"Deleted habit: {args.name}")

def build_parser():
    """Construct the argparse CLI parser with all subcommands."""
    p = argparse.ArgumentParser(prog="habit", description="Habit Tracker CLI")
    p.add_argument("--db", default="habits.db", help="SQLite db path (default: habits.db)")
    sub = p.add_subparsers(dest="cmd", required=True)

    s_add = sub.add_parser("add", help="Add a new habit")
    s_add.add_argument("--name", required=True)
    s_add.add_argument("--category", required=True)
    s_add.add_argument("--period", choices=["daily","weekly"], required=True)
    s_add.add_argument("--duration", default="8w")
    s_add.set_defaults(func=cmd_add)

    s_list = sub.add_parser("list", help="List habits")
    s_list.add_argument("--period", choices=["daily","weekly"])
    s_list.set_defaults(func=cmd_list)

    s_co = sub.add_parser("checkoff", help="Mark completion (1 per period)")
    s_co.add_argument("--name", required=True)
    s_co.add_argument("--at", help="ISO datetime, e.g. 2025-10-31T08:00")
    s_co.set_defaults(func=cmd_checkoff)

    s_hist = sub.add_parser("history", help="Show check-off history")
    s_hist.add_argument("--name", required=True)
    s_hist.set_defaults(func=cmd_history)

    s_an = sub.add_parser("analyze", help="Analytics")
    s_an.add_argument("kind", choices=["list","list-by-period","longest-one","longest-overall"])
    s_an.add_argument("--name")
    s_an.add_argument("--period", choices=["daily","weekly"])
    s_an.set_defaults(func=cmd_analyze)

    s_seed = sub.add_parser("seed", help="Load predefined demo data")
    s_seed.set_defaults(func=cmd_seed)

    s_edit = sub.add_parser("edit", help="Edit a habit field")
    s_edit.add_argument("--name", required=True)
    s_edit.add_argument("--field", choices=["name","category","frequency","duration"], required=True)
    s_edit.add_argument("--value", required=True)
    s_edit.set_defaults(func=cmd_edit)

    s_del = sub.add_parser("delete", help="Delete a habit")
    s_del.add_argument("--name", required=True)
    s_del.set_defaults(func=cmd_delete)

    s_menu = sub.add_parser("menu", help="Interactive menu (text UI)")
    s_menu.set_defaults(func=lambda args: run_menu(db_path=args.db))

    return p

def main():
    """Entrypoint used by `python -m habit_tracker.main ...`."""
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()
