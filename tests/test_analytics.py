"""Unit tests for the functional analytics module, using the 4-week fixture."""

import copy
from datetime import date, datetime

import pytest

import analytics
from habit import Habit, Periodicity

EXPECTED_LONGEST = {
    "Brush teeth": 28,
    "Read 20 pages": 10,
    "Drink 2L of water": 7,
    "Clean the flat": 4,
    "Call parents": 2,
}


def by_name(habits, name):
    return next(h for h in habits if h.name == name)


class TestListing:
    def test_get_all_habits_returns_all_five(self, habits):
        assert analytics.get_habit_names(reversed(habits)) == list(EXPECTED_LONGEST)

    def test_filter_daily(self, habits):
        names = [h.name for h in analytics.filter_habits_by_periodicity(habits, "daily")]
        assert names == ["Brush teeth", "Read 20 pages", "Drink 2L of water"]

    def test_filter_weekly(self, habits):
        names = [h.name for h in analytics.filter_habits_by_periodicity(habits, Periodicity.WEEKLY)]
        assert names == ["Clean the flat", "Call parents"]

    def test_empty_input(self):
        assert analytics.get_all_habits([]) == []
        assert analytics.get_longest_streak_all([]) is None


class TestStreaks:
    @pytest.mark.parametrize("name, expected", EXPECTED_LONGEST.items())
    def test_longest_streak_of_each_fixture_habit(self, habits, name, expected):
        assert analytics.longest_streak(by_name(habits, name)) == expected

    def test_longest_streak_of_all_habits(self, habits):
        habit, streak = analytics.get_longest_streak_all(habits)
        assert (habit.name, streak) == ("Brush teeth", 28)

    def test_longest_streak_for_given_habit_id(self, habits):
        assert analytics.get_longest_streak_for_habit(habits, 2) == 10
        assert analytics.get_longest_streak_for_habit(habits, 99) is None

    def test_no_completions_means_zero(self):
        assert analytics.calculate_streak([], Periodicity.DAILY) == 0
        assert analytics.calculate_current_streak([], Periodicity.DAILY) == 0

    def test_single_day_gap_breaks_streak(self):
        days = [datetime(2026, 9, d) for d in (1, 2, 3, 5, 6)]
        assert analytics.calculate_streak(days, Periodicity.DAILY) == 3

    def test_duplicate_check_offs_count_once(self):
        days = [datetime(2026, 9, 1, 8), datetime(2026, 9, 1, 20), datetime(2026, 9, 2, 9)]
        assert analytics.calculate_streak(days, Periodicity.DAILY) == 2

    def test_weekly_streak_across_month_and_year_boundary(self):
        weeks = [datetime(2025, 12, 24), datetime(2025, 12, 31), datetime(2026, 1, 8)]
        assert analytics.calculate_streak(weeks, Periodicity.WEEKLY) == 3

    def test_unsorted_input_is_handled(self):
        days = [datetime(2026, 9, d) for d in (3, 1, 2)]
        assert analytics.calculate_streak(days, Periodicity.DAILY) == 3

    def test_current_streak_alive_until_period_is_over(self, habits, day_after_fixture):
        # the fixture ends on Sunday 2026-10-04; on Monday the streak is still alive
        brush = by_name(habits, "Brush teeth")
        assert analytics.current_streak(brush, day_after_fixture) == 28
        assert analytics.current_streak(brush, date(2026, 10, 6)) == 0

    def test_current_streak_of_broken_habits(self, habits, day_after_fixture):
        assert analytics.current_streak(by_name(habits, "Read 20 pages"), day_after_fixture) == 7
        assert analytics.current_streak(by_name(habits, "Call parents"), day_after_fixture) == 1


class TestStruggles:
    def test_missed_periods_in_fixture_window(self, habits):
        start, end = date(2026, 9, 7), date(2026, 10, 4)
        missed = {h.name: analytics.missed_periods(h, start, end) for h in habits}
        assert missed == {"Brush teeth": 0, "Read 20 pages": 2, "Drink 2L of water": 6,
                          "Clean the flat": 0, "Call parents": 1}

    def test_periods_before_creation_are_not_missed(self, habits):
        brush = by_name(habits, "Brush teeth")
        assert analytics.missed_periods(brush, date(2026, 8, 1), date(2026, 9, 30)) == 0

    def test_completion_rate(self, habits):
        rate = analytics.completion_rate(by_name(habits, "Call parents"),
                                         date(2026, 9, 7), date(2026, 10, 4))
        assert rate == pytest.approx(0.75)

    def test_previous_month(self):
        assert analytics.previous_month(date(2026, 10, 15)) == (date(2026, 9, 1), date(2026, 9, 30))
        assert analytics.previous_month(date(2026, 1, 3)) == (date(2025, 12, 1), date(2025, 12, 31))

    def test_rank_struggles_worst_first(self, habits):
        # September 2026: Call parents misses 1 of 3 finished weeks (67%),
        # Drink 2L of water misses 6 of 24 days (75%)
        start, end = analytics.previous_month(date(2026, 10, 15))
        ranking = analytics.rank_struggles(habits, start, end)
        assert [r[0].name for r in ranking[:2]] == ["Call parents", "Drink 2L of water"]
        assert ranking[-1][2] == 1.0

    def test_unfinished_week_is_not_counted_as_missed(self, habits):
        # Wed 30 Sep lies in the week 28 Sep - 4 Oct, which is not over yet
        clean = by_name(habits, "Clean the flat")
        assert analytics.missed_periods(clean, date(2026, 9, 1), date(2026, 9, 30)) == 0
        assert analytics.completion_rate(clean, date(2026, 9, 1), date(2026, 9, 30)) == 1.0

    def test_habits_created_after_window_are_ignored(self):
        late = Habit("New", "daily", created_at=datetime(2026, 11, 1))
        assert analytics.rank_struggles([late], date(2026, 9, 1), date(2026, 9, 30)) == []


def test_analytics_functions_do_not_mutate_input(habits):
    snapshot = copy.deepcopy(habits)
    analytics.get_all_habits(habits)
    analytics.filter_habits_by_periodicity(habits, "weekly")
    analytics.get_longest_streak_all(habits)
    analytics.rank_struggles(habits, date(2026, 9, 1), date(2026, 9, 30))
    assert habits == snapshot
