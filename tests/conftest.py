"""Shared pytest fixtures: an in-memory database seeded with the example data."""

from datetime import date

import pytest

from db import DatabaseManager
from fixtures import FIXTURE_START, build_predefined_habits, seed_database


@pytest.fixture
def db():
    """An empty, throw-away in-memory database."""
    manager = DatabaseManager(":memory:")
    yield manager
    manager.close()


@pytest.fixture
def seeded_db(db):
    """The in-memory database holding the 5 predefined habits (4 weeks of data)."""
    seed_database(db, start=FIXTURE_START)
    return db


@pytest.fixture
def habits():
    """The 5 predefined habits as plain objects, ids 1-5 assigned."""
    result = build_predefined_habits(FIXTURE_START)
    for number, habit in enumerate(result, start=1):
        habit.habit_id = number
    return result


@pytest.fixture
def day_after_fixture():
    """The day directly after the 4-week fixture window."""
    return date(2026, 10, 5)
