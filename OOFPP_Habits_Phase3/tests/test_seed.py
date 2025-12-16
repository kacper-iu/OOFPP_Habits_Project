"""Tests for the predefined demo data seeding (idempotent behavior)."""

from habit_tracker.use_cases import PredefinedHabits
from habit_tracker.storage import Storage


def test_seed_is_idempotent(tmp_path):
    """Seeding twice should not duplicate checkoffs; counts remain consistent."""
    db = tmp_path / "h.db"
    pf = PredefinedHabits()

    # first seed
    pf.report_predefined_habits(file_db=str(db))
    st = Storage(str(db))
    habits = st.list_habits()
    names = {h.name for h in habits}
    assert {"Drink water", "Read 20 pages", "Walk 30 minutes", "Meal prep", "Deep clean"}.issubset(names)

    # counts exact (fresh DB)
    daily_28 = st.list_checkoffs("Drink water")
    weekly_4 = st.list_checkoffs("Meal prep")
    assert len(daily_28) == 28
    assert len(weekly_4) == 4

    # seed again — counts unchanged (idempotent)
    pf.report_predefined_habits(file_db=str(db))
    assert len(st.list_checkoffs("Drink water")) == 28
    assert len(st.list_checkoffs("Meal prep")) == 4
