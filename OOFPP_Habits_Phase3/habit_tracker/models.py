"""Domain models for the Habit Tracker."""

from dataclasses import dataclass
from datetime import datetime

@dataclass(frozen=True)
class Habit:
    """Immutable domain entity describing a habit.

    Attributes:
        name: Unique name of the habit (primary identifier).
        category: Free-form grouping label (e.g., 'health', 'fitness').
        frequency: Periodicity of the habit, either 'daily' or 'weekly'.
        duration: Free-form horizon label (e.g., '8w').
        created_at: Creation timestamp (UTC or local ISO-consistent).
        archived: Flag indicating hidden/retired habits (not used in analytics).
    """
    name: str
    category: str
    frequency: str   # 'daily' | 'weekly'
    duration: str    # e.g. '8w'
    created_at: datetime
    archived: bool = False
