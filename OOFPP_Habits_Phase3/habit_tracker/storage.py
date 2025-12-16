"""SQLite persistence layer (Repository).

- Creates schema on first use.
- Enforces one check-off per period with a UNIQUE constraint.
- Uses FOREIGN KEYs with ON DELETE/UPDATE CASCADE.
- Enables foreign keys for every connection (SQLite requires per-connection PRAGMA).
"""

import sqlite3
from datetime import datetime
from typing import List, Optional, Dict
from .models import Habit
from .analytics_fp import period_key

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS habits (
  name TEXT PRIMARY KEY,
  category TEXT NOT NULL,
  frequency TEXT NOT NULL CHECK (frequency IN ('daily','weekly')),
  duration TEXT NOT NULL,
  created_at TEXT NOT NULL,
  archived INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS checkoffs (
  id TEXT PRIMARY KEY,
  habit_name TEXT NOT NULL
    REFERENCES habits(name)
    ON DELETE CASCADE
    ON UPDATE CASCADE,
  ts TEXT NOT NULL,
  period_key TEXT NOT NULL,
  UNIQUE(habit_name, period_key)
);

CREATE INDEX IF NOT EXISTS idx_checkoffs_habit_ts ON checkoffs(habit_name, ts);
"""

class Storage:
    """High-level CRUD and query methods for habits and check-offs."""

    def __init__(self, db_path: str = "habits.db"):
        """Initialize the repository and ensure the schema exists."""
        self.db_path = db_path
        with sqlite3.connect(self.db_path) as conn:
            conn.executescript(SCHEMA)

    def _conn(self):
        """Open a new connection with foreign keys enabled (required per-connection)."""
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    # ---------- habits ----------
    def add_habit(self, name: str, category: str, frequency: str, duration: str, created_at: datetime):
        """Insert a new habit row.

        Raises:
            sqlite3.IntegrityError: if the habit name already exists, or constraints fail.
        """
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO habits(name,category,frequency,duration,created_at,archived) VALUES (?,?,?,?,?,0)",
                (name, category, frequency, duration, created_at.isoformat()),
            )

    def list_habits(self) -> List[Habit]:
        """Return all non-archived habits."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT name,category,frequency,duration,created_at,archived FROM habits WHERE archived=0"
            ).fetchall()
        return [
            Habit(r[0], r[1], r[2], r[3], datetime.fromisoformat(r[4]), bool(r[5]))
            for r in rows
        ]

    def get_habit(self, name: str) -> Optional[Habit]:
        """Fetch a single habit by name, or None if not found."""
        with self._conn() as conn:
            row = conn.execute(
                "SELECT name,category,frequency,duration,created_at,archived FROM habits WHERE name=?",
                (name,)
            ).fetchone()
        if not row:
            return None
        return Habit(row[0], row[1], row[2], row[3], datetime.fromisoformat(row[4]), bool(row[5]))

    # ---------- checkoffs ----------
    def add_checkoff(self, name: str, ts: datetime):
        """Record one completion for a habit at timestamp `ts`.

        Enforces at most one check-off per period (UNIQUE on (habit_name, period_key)).

        Raises:
            ValueError: if the habit does not exist.
            sqlite3.IntegrityError: if a check-off for that period already exists.
        """
        habit = self.get_habit(name)
        if not habit:
            raise ValueError(f"habit '{name}' not found")
        pk = period_key(ts.isoformat(), habit.frequency)
        pk_str = f"{pk[0]}-{pk[1]}-{pk[2]}"
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO checkoffs(id, habit_name, ts, period_key) VALUES (?,?,?,?)",
                (f"{name}:{ts.isoformat()}", name, ts.isoformat(), pk_str),
            )

    def list_checkoffs(self, name: str) -> List[str]:
        """Return ISO timestamps of all check-offs for a habit in ascending time order."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT ts FROM checkoffs WHERE habit_name=? ORDER BY ts ASC", (name,)
            ).fetchall()
        return [r[0] for r in rows]

    # ---------- snapshot for analytics ----------
    def snapshot(self):
        """Return (habits, checks_by_habit) suitable for pure analytics functions."""
        habits = self.list_habits()
        checks_by_habit: Dict[str, List[str]] = {}
        with self._conn() as conn:
            for h in habits:
                rows = conn.execute(
                    "SELECT ts FROM checkoffs WHERE habit_name=? ORDER BY ts ASC", (h.name,)
                ).fetchall()
                checks_by_habit[h.name] = [r[0] for r in rows]
        return habits, checks_by_habit

    # ---------- edit/delete ----------
    def edit_habit(self, name: str, field: str, new_value: str):
        """Edit a single field of a habit.

        Allowed fields: 'name', 'category', 'frequency', 'duration'.
        With ON UPDATE CASCADE on checkoffs.habit_name, renaming a habit updates child rows.

        Raises:
            ValueError: if `field` is not editable.
        """
        if field not in {"name", "category", "frequency", "duration"}:
            raise ValueError("editable fields: name/category/frequency/duration")

        with self._conn() as conn:
            if field == "name":
                conn.execute("UPDATE habits SET name=? WHERE name=?", (new_value, name))
            else:
                conn.execute(f"UPDATE habits SET {field}=? WHERE name=?", (new_value, name))

    def delete_habit(self, name: str):
        """Delete a habit and cascade-delete its check-offs."""
        with self._conn() as conn:
            conn.execute("DELETE FROM habits WHERE name=?", (name,))
