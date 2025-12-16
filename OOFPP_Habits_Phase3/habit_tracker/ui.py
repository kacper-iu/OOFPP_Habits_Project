"""Text-based UI (interactive menu) for the Habit Tracker.

This module provides a friendly, numbered menu with prompts and clear messages,
including guidance when a user attempts to check off a habit more than once per period.
"""

from __future__ import annotations
import os
import sqlite3
from datetime import datetime
from shutil import get_terminal_size

from .storage import Storage
from .use_cases import PredefinedHabits
from .analytics_fp import list_all, list_by_periodicity, longest_streak, longest_overall


def _width() -> int:
    """Compute a neat UI width bounded to [60, 100] columns for consistent boxes."""
    try:
        return max(60, min(100, get_terminal_size().columns))
    except Exception:
        return 80

def line(char: str = "─") -> None:
    """Print a horizontal rule across the UI width."""
    print(char * _width())

def box_title(title: str) -> None:
    """Render a single-line title inside a box frame."""
    w = _width()
    print("┌" + "─" * (w - 2) + "┐")
    mid = f"  {title}  "
    pad = w - 2 - len(mid)
    print("│" + mid + " " * max(0, pad) + "│")
    print("└" + "─" * (w - 2) + "┘")

def pause() -> None:
    """Block until the user presses Enter."""
    input("\nPress Enter to continue... ")

def prompt(msg: str, default: str | None = None) -> str:
    """Prompt for a string with an optional default value."""
    val = input(f"{msg}{' ['+default+']' if default else ''}: ").strip()
    return val if val else (default or "")

def choose(options: list[str], question: str = "Choose an option") -> int:
    """Ask the user to pick one of the provided options (1-based index)."""
    print()
    for i, opt in enumerate(options, 1):
        print(f" {i}. {opt}")
    while True:
        sel = input(f"\n{question} (1-{len(options)}): ").strip()
        if sel.isdigit() and 1 <= int(sel) <= len(options):
            return int(sel)
        print("Invalid choice. Try again.")

def run_menu(db_path: str = "habits.db") -> None:
    """Launch the interactive menu (TUI).

    Args:
        db_path: Path to the SQLite database used by the session.
    """
    # Greeting splash (shown once)
    os.system("cls" if os.name == "nt" else "clear")
    box_title("Welcome to Habit Tracker")
    print("This assistant will help you create habits, check them off, and view your streaks.\n")
    pause()

    st = Storage(db_path)

    while True:
        os.system("cls" if os.name == "nt" else "clear")
        box_title("HABIT TRACKER — Welcome!")
        print("Track daily/weekly habits, check them off, and see your streaks.\n")
        line()
        choice = choose([
            "Add a habit",
            "List habits",
            "Check off a habit",
            "Show habit history",
            "Analyze (lists & streaks)",
            "Edit a habit",
            "Delete a habit",
            "Load demo data (5 habits, 4 weeks)",
            "Exit"
        ])

        # 1) Add
        if choice == 1:
            os.system("cls" if os.name == "nt" else "clear")
            box_title("Add a new habit")
            name = prompt("Name (unique)")
            category = prompt("Category (e.g., health, fitness, learning)", "general")
            period = ""
            while period not in {"daily", "weekly"}:
                period = prompt("Period (daily/weekly)").lower()
            duration = prompt("Duration label (free, e.g., 8w)", "8w")
            try:
                st.add_habit(name, category, period, duration, created_at=datetime.now())
                print(f"\n✓ Added: {name} [{period}] ({category})")
            except Exception as e:
                print(f"\nError: {e}")
            pause()

        # 2) List
        elif choice == 2:
            os.system("cls" if os.name == "nt" else "clear")
            box_title("Your habits")
            habits = st.list_habits()
            if not habits:
                print("(no habits yet)")
            else:
                filt = choose(["All", "Daily only", "Weekly only"], "Filter")
                if filt == 2:
                    habits = [h for h in habits if h.frequency == "daily"]
                elif filt == 3:
                    habits = [h for h in habits if h.frequency == "weekly"]
                print()
                for h in habits:
                    print(f"- {h.name} [{h.frequency}] ({h.category}) — started {h.created_at.date()}")
            pause()

        # 3) Checkoff
        elif choice == 3:
            os.system("cls" if os.name == "nt" else "clear")
            box_title("Check off a habit")
            name = prompt("Habit name")
            h = st.get_habit(name)
            if not h:
                print("Habit not found.")
                pause()
                continue

            ts_txt = prompt("Timestamp (ISO) or leave empty for now")
            ts = None
            if ts_txt:
                try:
                    ts = datetime.fromisoformat(ts_txt)
                except Exception:
                    print("Invalid timestamp format. Use e.g. 2025-10-31T08:00")
                    pause()
                    continue

            try:
                st.add_checkoff(h.name, ts or datetime.now())
                print(f"\n✓ Checked off: {h.name}")
            except sqlite3.IntegrityError:
                # Friendly, period-aware message
                if ts_txt:
                    when_text = "that day" if h.frequency == "daily" else "that week"
                    next_text = "the next day" if h.frequency == "daily" else "the next week"
                else:
                    when_text = "today" if h.frequency == "daily" else "this week"
                    next_text = "tomorrow" if h.frequency == "daily" else "next week"
                print(f"\nYou have already checked off '{h.name}' {when_text}. Please try again {next_text}.")
            except Exception as e:
                print(f"\nError: {e}")
            pause()

        # 4) History
        elif choice == 4:
            os.system("cls" if os.name == "nt" else "clear")
            box_title("Habit history")
            name = prompt("Habit name")
            if not st.get_habit(name):
                print("Habit not found.")
            else:
                checks = st.list_checkoffs(name)
                if not checks:
                    print("(no check-offs yet)")
                else:
                    for ts in checks:
                        print(ts)
            pause()

        # 5) Analyze
        elif choice == 5:
            os.system("cls" if os.name == "nt" else "clear")
            box_title("Analytics")
            habits, checks_by_habit = st.snapshot()
            sub = choose([
                "List all habits",
                "List by period (daily/weekly)",
                "Longest streak for one habit",
                "Longest streak overall"
            ], "What do you want to see?")
            if sub == 1:
                for h in list_all(habits):
                    print(f"- {h.name} [{h.frequency}]")
            elif sub == 2:
                p = ""
                while p not in {"daily", "weekly"}:
                    p = prompt("Period (daily/weekly)").lower()
                for h in list_by_periodicity(habits, p):
                    print(f"- {h.name} [{h.frequency}]")
            elif sub == 3:
                name = prompt("Habit name")
                h = st.get_habit(name)
                if not h:
                    print("Habit not found.")
                else:
                    streak = longest_streak(checks_by_habit.get(h.name, []), h.frequency)
                    print(f"Longest for '{h.name}': {streak}")
            elif sub == 4:
                name, streak = longest_overall(habits, checks_by_habit)
                print(f"Longest overall: {name} — {streak}")
            pause()

        # 6) Edit
        elif choice == 6:
            os.system("cls" if os.name == "nt" else "clear")
            box_title("Edit a habit")
            name = prompt("Habit name")
            if not st.get_habit(name):
                print("Habit not found.")
                pause()
                continue
            field_idx = choose(["name", "category", "frequency", "duration"], "Field to change")
            field = ["name", "category", "frequency", "duration"][field_idx - 1]
            new_value = prompt(f"New value for {field}")
            try:
                st.edit_habit(name, field, new_value)
                print(f"\n✓ Updated {field} for {name}")
            except Exception as e:
                print(f"\nError: {e}")
            pause()

        # 7) Delete
        elif choice == 7:
            os.system("cls" if os.name == "nt" else "clear")
            box_title("Delete a habit")
            name = prompt("Habit name")
            if not st.get_habit(name):
                print("Habit not found.")
                pause()
                continue
            confirm = prompt("Type the habit name to confirm delete").strip()
            if confirm == name:
                st.delete_habit(name)
                print(f"\n✓ Deleted {name}")
            else:
                print("\nCancelled.")
            pause()

        # 8) Seed
        elif choice == 8:
            os.system("cls" if os.name == "nt" else "clear")
            box_title("Load demo data")
            PredefinedHabits().report_predefined_habits(file_db=db_path)
            print("✓ Seeded 5 habits with 4 weeks of check-offs.")
            pause()

        # 9) Exit
        elif choice == 9:
            print("\nGoodbye! 👋")
            break
