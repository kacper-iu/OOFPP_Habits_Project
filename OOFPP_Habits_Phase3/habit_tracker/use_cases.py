"""Application use-cases (seed/demo helpers).

Currently provides:
- PredefinedHabits: seed five demo habits and example check-offs (idempotent).
"""

from __future__ import annotations
import sqlite3
from datetime import datetime, timedelta
from .storage import Storage

class PredefinedHabits:
    """Seed five demo habits (3 daily, 2 weekly) plus four weeks of history.

    The method is idempotent: if some periods already exist, duplicates are skipped.

    Example:
        PredefinedHabits().report_predefined_habits("habits.db")
    """

    def report_predefined_habits(self, file_db: str = "habits.db"):
        """Insert demo habits and check-offs into the target database.

        Args:
            file_db: Path to the SQLite database file to populate.
        """
        st = Storage(file_db)
        base = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)

        daily = [
            ("Drink water", "health", "daily", "8w"),
            ("Read 20 pages", "learning", "daily", "6w"),
            ("Walk 30 minutes", "fitness", "daily", "12w"),
        ]
        weekly = [
            ("Meal prep", "nutrition", "weekly", "10w"),
            ("Deep clean", "home", "weekly", "10w"),
        ]

        # Create habits if missing (created ~30 days ago so history lines up)
        for name, cat, freq, dur in daily + weekly:
            if not st.get_habit(name):
                st.add_habit(name, cat, freq, dur, created_at=base - timedelta(days=30))

        # Daily: last 28 days (one per day)
        for name, *_ in daily:
            for d in range(28, 0, -1):
                try:
                    st.add_checkoff(name, base - timedelta(days=d))
                except sqlite3.IntegrityError:
                    # Already have this period — skip
                    pass

        # Weekly: last 4 weeks (one per week)
        for name, *_ in weekly:
            for w in range(4, 0, -1):
                try:
                    st.add_checkoff(name, base - timedelta(weeks=w))
                except sqlite3.IntegrityError:
                    pass
