"""Five predefined habits with four weeks (28 days) of example tracking data.

The data is used in two ways:

* as the **test fixture** of the unit test suite (with a fixed start date,
  so expected streaks are known in advance), and
* as **demo data** for new users (menu option "Load example data"), placed
  in the four full weeks before the current week.

Completions are described as ``(day_offset, "HH:MM")`` pairs relative to
the first day of the four-week window, which is always a Monday.

Expected results of the 28-day window:

==================  =======  ==============  ===============
Habit               Period   Completions     Longest streak
==================  =======  ==============  ===============
Brush teeth         daily    28 / 28 days    28
Read 20 pages       daily    26 / 28 days    10
Drink 2L of water   daily    22 / 28 days     7
Clean the flat      weekly    4 / 4 weeks     4
Call parents        weekly    3 / 4 weeks     2
==================  =======  ==============  ===============
"""

from datetime import date, datetime, time, timedelta
from typing import Dict, List, Optional, Tuple

from db import DatabaseManager
from habit import Habit, Periodicity

#: Start of the fixed four-week window used by the tests (a Monday).
FIXTURE_START = date(2026, 9, 7)
FIXTURE_DAYS = 28

_Spec = Dict[str, object]


def _days(skip: Tuple[int, ...] = (), at: str = "08:00") -> List[Tuple[int, str]]:
    return [(day, at) for day in range(FIXTURE_DAYS) if day not in skip]


PREDEFINED_HABITS: List[_Spec] = [
    {
        "name": "Brush teeth",
        "description": "Brush teeth for two minutes before bed",
        "periodicity": Periodicity.DAILY,
        "completions": _days(at="22:15"),
    },
    {
        "name": "Read 20 pages",
        "description": "Read at least 20 pages of a book",
        "periodicity": Periodicity.DAILY,
        "completions": _days(skip=(9, 20), at="21:00"),
    },
    {
        "name": "Drink 2L of water",
        "description": "Drink at least two litres of water during the day",
        "periodicity": Periodicity.DAILY,
        "completions": _days(skip=(3, 4, 12, 13, 14, 22), at="18:30"),
    },
    {
        "name": "Clean the flat",
        "description": "Vacuum and tidy up the whole flat",
        "periodicity": Periodicity.WEEKLY,
        "completions": [(5, "10:00"), (12, "11:30"), (19, "09:45"), (26, "10:15")],
    },
    {
        "name": "Call parents",
        "description": "Phone call with mum and dad",
        "periodicity": Periodicity.WEEKLY,
        # nothing in week 3 (days 14-20) -> the habit is broken once
        "completions": [(6, "19:00"), (13, "18:00"), (22, "20:30"), (27, "19:30")],
    },
]


def default_start(today: Optional[date] = None) -> date:
    """Return the Monday four weeks before the current week.

    Example data then covers the last four *complete* weeks.
    """
    today = today or date.today()
    this_monday = today - timedelta(days=today.weekday())
    return this_monday - timedelta(weeks=4)


def build_predefined_habits(start: date = FIXTURE_START) -> List[Habit]:
    """Create the five predefined habits with their tracking data (not saved)."""

    def to_datetime(offset: int, clock: str) -> datetime:
        return datetime.combine(start + timedelta(days=offset), time.fromisoformat(clock))

    return [
        Habit(
            name=spec["name"],
            description=spec["description"],
            periodicity=spec["periodicity"],
            created_at=datetime.combine(start, time(7, 0)),
            completions=[to_datetime(o, c) for o, c in spec["completions"]],
        )
        for spec in PREDEFINED_HABITS
    ]


def seed_database(db: DatabaseManager, start: Optional[date] = None) -> List[Habit]:
    """Store the predefined habits in ``db``, skipping names that already exist.

    :param start: first day of the four-week window; defaults to
        :func:`default_start`.
    :returns: the habits that were actually inserted.
    """
    start = start or default_start()
    new = [h for h in build_predefined_habits(start) if db.get_habit_by_name(h.name) is None]
    return [db.create_habit(h) for h in new]
