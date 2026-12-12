"""Integration tests for the SQLite persistence layer (in-memory database)."""

from datetime import datetime

import pytest

from db import DatabaseManager, DuplicateHabitError
from fixtures import FIXTURE_START, seed_database
from habit import Habit, Periodicity


def test_create_and_load_habit(db):
    created = db.create_habit(Habit("Meditate", "daily", "10 minutes",
                                    created_at=datetime(2026, 9, 1, 8, 0)))
    assert created.habit_id == 1
    loaded = db.get_habit(1)
    assert loaded.name == "Meditate"
    assert loaded.description == "10 minutes"
    assert loaded.periodicity is Periodicity.DAILY
    assert loaded.created_at == datetime(2026, 9, 1, 8, 0)


def test_duplicate_names_are_rejected_case_insensitively(db):
    db.create_habit(Habit("Meditate", "daily"))
    with pytest.raises(DuplicateHabitError):
        db.create_habit(Habit("meditate", "weekly"))


def test_completions_are_persisted_in_order(db):
    habit = db.create_habit(Habit("Run", "weekly", created_at=datetime(2026, 9, 1)))
    db.add_completion(habit.habit_id, datetime(2026, 9, 10, 7, 0))
    db.add_completion(habit.habit_id, datetime(2026, 9, 3, 7, 0))
    assert db.get_completions(habit.habit_id) == [datetime(2026, 9, 3, 7), datetime(2026, 9, 10, 7)]


def test_delete_cascades_to_completions(db):
    habit = db.create_habit(Habit("Run", "daily", created_at=datetime(2026, 9, 1)))
    db.add_completion(habit.habit_id, datetime(2026, 9, 2))
    assert db.delete_habit(habit.habit_id) is True
    assert db.get_habit(habit.habit_id) is None
    assert db.get_completions(habit.habit_id) == []
    assert db.delete_habit(habit.habit_id) is False


def test_get_habit_by_name(db):
    db.create_habit(Habit("Read", "daily"))
    assert db.get_habit_by_name(" read ").name == "Read"
    assert db.get_habit_by_name("unknown") is None


def test_seeded_fixture_has_five_habits_with_four_weeks(seeded_db):
    habits = seeded_db.list_habits()
    assert len(habits) == 5
    assert {h.periodicity for h in habits} == {Periodicity.DAILY, Periodicity.WEEKLY}
    all_dates = [c.date() for h in habits for c in h.completions]
    assert min(all_dates) == FIXTURE_START
    assert (max(all_dates) - min(all_dates)).days == 27


def test_seeding_twice_does_not_duplicate(seeded_db):
    assert seed_database(seeded_db, start=FIXTURE_START) == []
    assert len(seeded_db.list_habits()) == 5


def test_data_survives_reopening_the_file(tmp_path):
    path = str(tmp_path / "habits.db")
    with DatabaseManager(path) as db:
        db.create_habit(Habit("Stretch", "daily", created_at=datetime(2026, 9, 1)))
        db.add_completion(1, datetime(2026, 9, 2, 6, 0))
    with DatabaseManager(path) as db:
        habit = db.get_habit(1)
        assert habit.name == "Stretch"
        assert habit.completions == [datetime(2026, 9, 2, 6, 0)]
