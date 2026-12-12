"""Domain model of the habit tracker.

This module contains the object-oriented core of the application:

* :class:`Periodicity` - the supported habit periods (daily and weekly).
* :class:`Habit` - a habit with a task specification, a periodicity, a
  creation timestamp and the list of timestamps at which its task was
  checked off.

The class knows nothing about storage or user interaction; persistence is
handled by :mod:`db` and analysis by :mod:`analytics`.
"""

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from enum import Enum
from typing import List, Optional, Union

DateLike = Union[date, datetime]


class Periodicity(str, Enum):
    """The period in which a habit's task has to be completed at least once."""

    DAILY = "daily"
    WEEKLY = "weekly"

    @classmethod
    def parse(cls, value: Union[str, "Periodicity"]) -> "Periodicity":
        """Convert user input such as ``"Daily"`` or ``"w"`` into a Periodicity.

        :raises ValueError: if the value is not a known periodicity.
        """
        if isinstance(value, Periodicity):
            return value
        text = str(value).strip().lower()
        for member in cls:
            if text in (member.value, member.value[0]):
                return member
        raise ValueError(
            "Unknown periodicity {!r}; use 'daily' or 'weekly'.".format(value)
        )

    def period_index(self, moment: DateLike) -> int:
        """Return a consecutive integer number for the period containing ``moment``.

        Two periods are adjacent exactly when their indices differ by one,
        which makes streak computation simple integer arithmetic.
        Daily periods are numbered by calendar day, weekly periods by ISO
        week (Monday to Sunday).
        """
        day = moment.date() if isinstance(moment, datetime) else moment
        ordinal = day.toordinal()
        if self is Periodicity.DAILY:
            return ordinal
        # date.toordinal() == 1 is a Monday, so (ordinal - 1) // 7 changes
        # value exactly at the start of every ISO week.
        return (ordinal - 1) // 7

    def period_start(self, moment: DateLike) -> date:
        """Return the first calendar day of the period containing ``moment``."""
        day = moment.date() if isinstance(moment, datetime) else moment
        if self is Periodicity.DAILY:
            return day
        return day - timedelta(days=day.weekday())


@dataclass
class Habit:
    """A clearly defined task that has to be completed periodically.

    :param name: short, unique task specification, e.g. ``"Brush teeth"``.
    :param periodicity: how often the task must be completed.
    :param description: optional longer explanation of the task.
    :param created_at: when the habit was defined (defaults to now).
    :param completions: timestamps at which the task was checked off.
    :param habit_id: database identifier; ``None`` until the habit is saved.
    """

    name: str
    periodicity: Periodicity
    description: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    completions: List[datetime] = field(default_factory=list)
    habit_id: Optional[int] = None

    def __post_init__(self) -> None:
        self.name = (self.name or "").strip()
        if not self.name:
            raise ValueError("A habit needs a non-empty name.")
        self.periodicity = Periodicity.parse(self.periodicity)
        self.completions = sorted(self.completions)

    # ------------------------------------------------------------------ queries
    def is_completed_in_period(self, moment: Optional[DateLike] = None) -> bool:
        """Return True if the task was checked off in the period of ``moment``.

        :param moment: any date/datetime inside the period; defaults to now.
        """
        moment = moment or datetime.now()
        target = self.periodicity.period_index(moment)
        return any(
            self.periodicity.period_index(done) == target for done in self.completions
        )

    def last_completed(self) -> Optional[datetime]:
        """Return the most recent check-off, or ``None`` if there is none."""
        return self.completions[-1] if self.completions else None

    # ---------------------------------------------------------------- commands
    def complete_task(self, timestamp: Optional[datetime] = None) -> bool:
        """Check off the habit's task.

        A habit only needs to be completed once per period, so a second
        check-off inside the same period is ignored.

        :param timestamp: when the task was done; defaults to now.
        :returns: True if the completion was recorded, False if the task had
            already been completed in that period.
        :raises ValueError: if the timestamp lies before the habit's creation
            day or in the future.
        """
        timestamp = timestamp or datetime.now()
        if timestamp.date() < self.created_at.date():
            raise ValueError("A task cannot be completed before the habit existed.")
        if timestamp > datetime.now() + timedelta(minutes=1):
            raise ValueError("A task cannot be completed in the future.")
        if self.is_completed_in_period(timestamp):
            return False
        self.completions.append(timestamp)
        self.completions.sort()
        return True

    def __str__(self) -> str:
        ident = "#{} ".format(self.habit_id) if self.habit_id is not None else ""
        return "{}{} ({})".format(ident, self.name, self.periodicity.value)
