"""Unit tests for the Habit class and Periodicity enum."""

from datetime import date, datetime, timedelta

import pytest

from habit import Habit, Periodicity


def make(periodicity="daily", created=datetime(2026, 9, 7, 7, 0)):
    return Habit("Test habit", periodicity, created_at=created)


class TestPeriodicity:
    @pytest.mark.parametrize("text, expected", [
        ("daily", Periodicity.DAILY), ("WEEKLY", Periodicity.WEEKLY),
        (" d ", Periodicity.DAILY), ("w", Periodicity.WEEKLY),
    ])
    def test_parse_accepts_user_input(self, text, expected):
        assert Periodicity.parse(text) is expected

    def test_parse_rejects_unknown_value(self):
        with pytest.raises(ValueError):
            Periodicity.parse("monthly")

    def test_daily_indices_are_consecutive_days(self):
        p = Periodicity.DAILY
        assert p.period_index(date(2026, 9, 8)) - p.period_index(date(2026, 9, 7)) == 1

    def test_weekly_index_changes_on_monday(self):
        p = Periodicity.WEEKLY
        sunday, monday = date(2026, 9, 13), date(2026, 9, 14)
        assert p.period_index(date(2026, 9, 7)) == p.period_index(sunday)
        assert p.period_index(monday) == p.period_index(sunday) + 1

    def test_period_start_of_week_is_monday(self):
        assert Periodicity.WEEKLY.period_start(date(2026, 9, 10)) == date(2026, 9, 7)


class TestHabit:
    def test_new_habit_has_creation_time_and_no_completions(self):
        habit = Habit("Meditate", "daily")
        assert habit.periodicity is Periodicity.DAILY
        assert isinstance(habit.created_at, datetime)
        assert habit.completions == []
        assert habit.habit_id is None

    def test_empty_name_is_rejected(self):
        with pytest.raises(ValueError):
            Habit("   ", "daily")

    def test_complete_task_records_timestamp(self):
        habit = make()
        moment = datetime(2026, 9, 8, 9, 30)
        assert habit.complete_task(moment) is True
        assert habit.completions == [moment]
        assert habit.last_completed() == moment

    def test_complete_task_defaults_to_now(self):
        habit = Habit("Meditate", "daily")
        assert habit.complete_task() is True
        assert habit.is_completed_in_period()

    def test_second_check_off_same_day_is_ignored(self):
        habit = make()
        assert habit.complete_task(datetime(2026, 9, 8, 8, 0))
        assert habit.complete_task(datetime(2026, 9, 8, 20, 0)) is False
        assert len(habit.completions) == 1

    def test_second_check_off_same_week_is_ignored_for_weekly(self):
        habit = make("weekly")
        assert habit.complete_task(datetime(2026, 9, 8))
        assert habit.complete_task(datetime(2026, 9, 13)) is False
        assert habit.complete_task(datetime(2026, 9, 14)) is True

    def test_cannot_complete_before_creation(self):
        with pytest.raises(ValueError):
            make().complete_task(datetime(2026, 9, 6, 12, 0))

    def test_cannot_complete_in_future(self):
        habit = Habit("Meditate", "daily")
        with pytest.raises(ValueError):
            habit.complete_task(datetime.now() + timedelta(days=1))

    def test_is_completed_in_period(self):
        habit = make("weekly")
        habit.complete_task(datetime(2026, 9, 9))
        assert habit.is_completed_in_period(date(2026, 9, 13))
        assert not habit.is_completed_in_period(date(2026, 9, 14))

    def test_str_contains_id_name_and_period(self):
        habit = make()
        habit.habit_id = 3
        assert str(habit) == "#3 Test habit (daily)"
