"""Analytics module of the habit tracker, written in the functional style.

Every function here is *pure*: it only reads its arguments, never mutates
them, never touches the database or the console, and always returns the
same result for the same input. Iteration is expressed with ``map``,
``filter``, ``reduce``, ``sorted`` and comprehensions instead of loops with
mutable state.

Required analyses (see the assignment):

* :func:`get_all_habits` - list of all currently tracked habits
* :func:`filter_habits_by_periodicity` - habits with the same periodicity
* :func:`get_longest_streak_all` - longest run streak of all habits
* :func:`get_longest_streak_for_habit` - longest run streak of one habit

Extra analyses: current streaks, missed periods, completion rate and
"which habits did I struggle with most last month?".
"""

from datetime import date, datetime, timedelta
from functools import reduce
from typing import Iterable, List, Optional, Sequence, Tuple, Union

from habit import DateLike, Habit, Periodicity


# --------------------------------------------------------------- listing
def get_all_habits(habits: Iterable[Habit]) -> List[Habit]:
    """Return all currently tracked habits, ordered by id and then by name."""
    return sorted(habits, key=lambda h: (h.habit_id is None, h.habit_id or 0, h.name))


def get_habit_names(habits: Iterable[Habit]) -> List[str]:
    """Return the names of all habits, in the order of :func:`get_all_habits`."""
    return list(map(lambda h: h.name, get_all_habits(habits)))


def filter_habits_by_periodicity(
    habits: Iterable[Habit], periodicity: Union[Periodicity, str]
) -> List[Habit]:
    """Return only the habits that have the given periodicity."""
    wanted = Periodicity.parse(periodicity)
    return get_all_habits(filter(lambda h: h.periodicity is wanted, habits))


# --------------------------------------------------------------- streaks
def completed_periods(completions: Iterable[datetime], periodicity: Periodicity) -> Tuple[int, ...]:
    """Map check-off timestamps to the sorted, de-duplicated period indices.

    Several check-offs within the same day (or week) count as one period.
    """
    return tuple(sorted(set(map(periodicity.period_index, completions))))


def _run_lengths(periods: Sequence[int]) -> Tuple[int, ...]:
    """Split sorted period numbers into lengths of consecutive runs: (1, 2, 3, 5, 6) -> (3, 2)."""
    if not periods:
        return ()

    def step(runs: Tuple[int, ...], pair: Tuple[int, int]) -> Tuple[int, ...]:
        previous, current = pair
        if current - previous == 1:
            return runs[:-1] + (runs[-1] + 1,)
        return runs + (1,)

    return reduce(step, zip(periods, periods[1:]), (1,))


def calculate_streak(completions: Iterable[datetime], periodicity: Periodicity) -> int:
    """Return the longest run of consecutive completed periods (0 if there are none)."""
    return max(_run_lengths(completed_periods(completions, periodicity)), default=0)


def calculate_current_streak(
    completions: Iterable[datetime],
    periodicity: Periodicity,
    today: Optional[DateLike] = None,
) -> int:
    """Return the streak that is still alive on ``today``.

    The current period is not over yet, so a streak whose last completion
    was in the *previous* period is still unbroken.
    """
    periods = completed_periods(completions, periodicity)
    if not periods:
        return 0
    now = periodicity.period_index(today or date.today())
    return _run_lengths(periods)[-1] if now - periods[-1] <= 1 else 0


def longest_streak(habit: Habit) -> int:
    """Return the longest streak ever achieved for one habit."""
    return calculate_streak(habit.completions, habit.periodicity)


def current_streak(habit: Habit, today: Optional[DateLike] = None) -> int:
    """Return the currently running streak of one habit."""
    return calculate_current_streak(habit.completions, habit.periodicity, today)


def get_longest_streak_all(habits: Iterable[Habit]) -> Optional[Tuple[Habit, int]]:
    """Return ``(habit, streak)`` for the habit with the longest streak.

    Ties are resolved in favour of the habit listed first. Returns ``None``
    when there are no habits.
    """
    scored = list(map(lambda h: (h, longest_streak(h)), get_all_habits(habits)))
    if not scored:
        return None
    return reduce(lambda best, item: item if item[1] > best[1] else best, scored)


def get_longest_streak_for_habit(habits: Iterable[Habit], habit_id: int) -> Optional[int]:
    """Return the longest streak of the habit with ``habit_id``, or ``None``."""
    match = next(filter(lambda h: h.habit_id == habit_id, habits), None)
    return longest_streak(match) if match is not None else None


# ------------------------------------------------------ struggle analysis
def _window(habit: Habit, start: date, end: date) -> range:
    """Return the numbers of the habit's periods that *end* between ``start`` and ``end``.

    A period that is still running on ``end`` (e.g. a week from Monday 30th to
    Sunday 6th for a window ending on the 30th) is not counted yet, and
    periods before the habit was created are skipped.
    """
    p = habit.periodicity
    first = max(p.period_index(start), p.period_index(habit.created_at))
    # the last period that is fully over at the end of ``end``
    last = p.period_index(end + timedelta(days=1)) - 1
    return range(first, last + 1)


def missed_periods(habit: Habit, start: date, end: date) -> int:
    """Count the periods between ``start`` and ``end`` (inclusive) without a check-off."""
    done = set(completed_periods(habit.completions, habit.periodicity))
    return len(list(filter(lambda i: i not in done, _window(habit, start, end))))


def completion_rate(habit: Habit, start: date, end: date) -> float:
    """Return the share (0.0-1.0) of periods in the window that were completed."""
    total = len(_window(habit, start, end))
    return (total - missed_periods(habit, start, end)) / total if total else 0.0


def previous_month(today: Optional[date] = None) -> Tuple[date, date]:
    """Return the first and last day of the calendar month before ``today``."""
    today = today or date.today()
    last_day = today.replace(day=1) - timedelta(days=1)
    return last_day.replace(day=1), last_day


def rank_struggles(
    habits: Iterable[Habit], start: date, end: date
) -> List[Tuple[Habit, int, float]]:
    """Rank habits by how much the user struggled with them in a time window.

    :returns: ``(habit, missed_periods, completion_rate)`` tuples, worst
        first (lowest completion rate, then most missed periods).
    """
    stats = map(
        lambda h: (h, missed_periods(h, start, end), completion_rate(h, start, end)),
        filter(lambda h: h.created_at.date() <= end, habits),
    )
    return sorted(stats, key=lambda s: (s[2], -s[1], s[0].name))
