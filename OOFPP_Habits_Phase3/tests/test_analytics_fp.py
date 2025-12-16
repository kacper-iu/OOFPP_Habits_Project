"""Unit tests for functional analytics helpers (pure functions)."""

from datetime import datetime, timedelta
from habit_tracker.analytics_fp import (
    longest_streak, list_by_periodicity, list_all
)
from habit_tracker.models import Habit


def iso(dt: datetime) -> str:
    """Helper: format a datetime to ISO string."""
    return dt.isoformat()


def test_longest_streak_daily():
    """Daily streak: 3 consecutive days, gap, then 2 -> longest should be 3."""
    base = datetime(2025, 1, 1, 9, 0)
    # 0,1,2 are consecutive; 4,5 are consecutive; gap between 2 and 4
    ts = [iso(base + timedelta(days=i)) for i in [0, 1, 2, 4, 5]]
    assert longest_streak(ts, "daily") == 3


def test_longest_streak_weekly_year_rollover():
    """Weekly streak across year boundary should count consecutively via ISO weeks."""
    # Weeks 51→52→1 (example timestamps) produce a 3-length streak
    ts = ["2024-12-18T09:00", "2024-12-25T09:00", "2025-01-02T09:00"]
    assert longest_streak(ts, "weekly") == 3


def test_list_helpers():
    """List utilities return all habits and filter by periodicity."""
    now = datetime(2025, 1, 1, 8, 0)
    habits = [
        Habit("h1", "c", "daily", "8w", now),
        Habit("h2", "c", "weekly", "8w", now),
        Habit("h3", "c", "daily", "6w", now),
    ]
    assert len(list_all(habits)) == 3
    daily = list_by_periodicity(habits, "daily")
    assert {h.name for h in daily} == {"h1", "h3"}
