"""Functional analytics (pure functions only, no I/O).

This module contains side-effect-free helpers used by the CLI/menu to compute:
- Period keys for timestamps (daily/weekly)
- Longest streak for a habit
- Longest streak across habits
- Simple listing utilities
"""

from __future__ import annotations
from datetime import datetime, date, timedelta
from typing import Iterable, List, Dict, Tuple, Literal

Period = Literal["daily", "weekly"]

def _to_dt(ts: str) -> datetime:
    """Parse an ISO 8601 timestamp string to a datetime."""
    return datetime.fromisoformat(ts)

def period_key(ts: str, frequency: Period) -> Tuple[int, int, int]:
    """Map a timestamp to a comparable 'period key'.

    For 'daily' habits: (year, month, day)
    For 'weekly' habits: (ISO_year, ISO_week, 0)

    Args:
        ts: ISO 8601 timestamp string.
        frequency: 'daily' or 'weekly'.

    Returns:
        A tuple representing the discrete period containing ts.
    """
    dt = _to_dt(ts)
    if frequency == "daily":
        return (dt.year, dt.month, dt.day)
    if frequency == "weekly":
        iso = dt.isocalendar()  # (iso_year, iso_week, iso_weekday)
        return (iso[0], iso[1], 0)
    raise ValueError("frequency must be 'daily' or 'weekly'")

def _step_key(key: Tuple[int, int, int], frequency: Period) -> Tuple[int, int, int]:
    """Return the next period key after `key` for the given frequency."""
    y, a, b = key
    if frequency == "daily":
        d = date(y, a, b) + timedelta(days=1)
        return (d.year, d.month, d.day)
    # weekly: anchor on Thursday for stable ISO week arithmetic
    d = date.fromisocalendar(y, a, 4) + timedelta(days=7)
    iso = d.isocalendar()
    return (iso[0], iso[1], 0)

def longest_streak_for_keys(keys: Iterable[Tuple[int, int, int]], frequency: Period) -> int:
    """Compute longest run of consecutive period keys.

    Args:
        keys: Iterable of period keys (e.g., from `period_key()`).
        frequency: 'daily' or 'weekly'.

    Returns:
        Length of the longest consecutive run.
    """
    s = sorted(set(keys))
    if not s:
        return 0
    best = run = 1
    for i in range(1, len(s)):
        if s[i] == _step_key(s[i - 1], frequency):
            run += 1
            best = max(best, run)
        else:
            run = 1
    return best

def longest_streak(checkoff_ts: Iterable[str], frequency: Period) -> int:
    """Compute longest streak for a list of ISO timestamps and a frequency."""
    keys = [period_key(ts, frequency) for ts in checkoff_ts]
    return longest_streak_for_keys(keys, frequency)

def list_all(habits: Iterable) -> List:
    """Return all habits as a list (identity helper)."""
    return list(habits)

def list_by_periodicity(habits: Iterable, period: Period):
    """Filter habits by periodicity ('daily' or 'weekly')."""
    return [h for h in habits if h.frequency == period]

def longest_overall(habits: Iterable, checks_by_habit: Dict[str, List[str]]) -> Tuple[str, int]:
    """Find the habit with the longest streak across all defined habits.

    Args:
        habits: Iterable of Habit objects.
        checks_by_habit: Mapping habit name -> sorted list of ISO timestamps.

    Returns:
        (habit_name, longest_streak_length). If no habits, (None, 0).
    """
    best_name, best_len = None, 0
    for h in habits:
        streak = longest_streak(checks_by_habit.get(h.name, []), h.frequency)
        if streak > best_len:
            best_len, best_name = streak, h.name
    return (best_name, best_len)
