"""Integration tests for the SQLite storage layer."""

import sqlite3
from datetime import datetime, timedelta
from habit_tracker.storage import Storage


def test_add_and_list_habits(tmp_path):
    """Adding a habit should make it appear in the non-archived list."""
    db = tmp_path / "h.db"
    st = Storage(str(db))
    st.add_habit("Drink water", "health", "daily", "8w", datetime(2025, 1, 1, 8))
    habits = st.list_habits()
    assert any(h.name == "Drink water" and h.frequency == "daily" for h in habits)


def test_checkoff_unique_per_period(tmp_path):
    """A habit can only be checked off once per period (UNIQUE(habit_name, period_key))."""
    db = tmp_path / "h.db"
    st = Storage(str(db))
    st.add_habit("Walk", "fitness", "daily", "8w", datetime(2025, 1, 1, 8))
    ts = datetime(2025, 1, 2, 9)
    st.add_checkoff("Walk", ts)
    try:
        st.add_checkoff("Walk", ts)  # same day -> same period_key
        assert False, "Expected UNIQUE constraint to raise"
    except sqlite3.IntegrityError:
        pass  # expected


def test_rename_updates_checkoffs(tmp_path):
    """Renaming a habit should cascade to checkoffs (ON UPDATE CASCADE)."""
    db = tmp_path / "h.db"
    st = Storage(str(db))
    st.add_habit("Read", "learning", "daily", "6w", datetime(2025, 1, 1, 8))
    st.add_checkoff("Read", datetime(2025, 1, 2, 9))
    # rename (should not violate FK; child rows update automatically)
    st.edit_habit("Read", "name", "Read 20 pages")
    assert st.get_habit("Read") is None
    assert st.get_habit("Read 20 pages") is not None
    hist = st.list_checkoffs("Read 20 pages")
    assert len(hist) == 1


def test_delete_cascade(tmp_path):
    """Deleting a habit should cascade-delete related checkoffs (ON DELETE CASCADE)."""
    db = tmp_path / "h.db"
    st = Storage(str(db))
    st.add_habit("Meal prep", "nutrition", "weekly", "10w", datetime(2025, 1, 1, 8))
    st.add_checkoff("Meal prep", datetime(2025, 1, 7, 9))
    st.delete_habit("Meal prep")
    assert st.get_habit("Meal prep") is None
    # table is ON DELETE CASCADE; related checkoffs are removed
    assert st.list_checkoffs("Meal prep") == []
