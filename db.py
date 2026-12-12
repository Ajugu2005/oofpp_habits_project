"""Persistence layer of the habit tracker, built on Python's built-in sqlite3.

:class:`DatabaseManager` is the only place in the application that contains
SQL. It turns rows into :class:`habit.Habit` objects and back, so the rest of
the code works purely with domain objects.

Schema::

    habits(id INTEGER PK, name TEXT UNIQUE, description TEXT,
           periodicity TEXT CHECK IN ('daily','weekly'), created_at TEXT)
    completions(id INTEGER PK, habit_id INTEGER FK -> habits.id ON DELETE CASCADE,
                completed_at TEXT)

All timestamps are stored as ISO-8601 strings.
"""

import sqlite3
from datetime import datetime
from typing import List, Optional

from habit import Habit, Periodicity

DEFAULT_DB_PATH = "habits.db"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS habits (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    description TEXT    NOT NULL DEFAULT '',
    periodicity TEXT    NOT NULL CHECK (periodicity IN ('daily', 'weekly')),
    created_at  TEXT    NOT NULL
);
CREATE TABLE IF NOT EXISTS completions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    habit_id     INTEGER NOT NULL REFERENCES habits(id) ON DELETE CASCADE,
    completed_at TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_completions_habit ON completions(habit_id);
"""


class DuplicateHabitError(ValueError):
    """Raised when a habit with the same name already exists."""


class DatabaseManager:
    """Create, read, update and delete habits and their completions.

    :param db_path: path of the SQLite file, or ``":memory:"`` for a
        throw-away database (used by the test suite).

    The manager can be used as a context manager::

        with DatabaseManager("habits.db") as db:
            db.list_habits()
    """

    def __init__(self, db_path: str = DEFAULT_DB_PATH) -> None:
        self.db_path = db_path
        self._conn = sqlite3.connect(db_path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    # ------------------------------------------------------------ lifecycle
    def close(self) -> None:
        """Close the underlying database connection."""
        self._conn.close()

    def __enter__(self) -> "DatabaseManager":
        return self

    def __exit__(self, *exc_info) -> None:
        self.close()

    # --------------------------------------------------------------- habits
    def create_habit(self, habit: Habit) -> Habit:
        """Insert a new habit (and any completions it already has).

        :returns: the same habit object with ``habit_id`` filled in.
        :raises DuplicateHabitError: if the name is already in use.
        """
        try:
            with self._conn:
                cursor = self._conn.execute(
                    "INSERT INTO habits (name, description, periodicity, created_at) "
                    "VALUES (?, ?, ?, ?)",
                    (
                        habit.name,
                        habit.description,
                        habit.periodicity.value,
                        habit.created_at.isoformat(timespec="seconds"),
                    ),
                )
                habit.habit_id = cursor.lastrowid
                self._conn.executemany(
                    "INSERT INTO completions (habit_id, completed_at) VALUES (?, ?)",
                    [
                        (habit.habit_id, done.isoformat(timespec="seconds"))
                        for done in habit.completions
                    ],
                )
        except sqlite3.IntegrityError as error:
            habit.habit_id = None
            raise DuplicateHabitError(
                "A habit called {!r} already exists.".format(habit.name)
            ) from error
        return habit

    def get_habit(self, habit_id: int) -> Optional[Habit]:
        """Return the habit with the given id, or ``None`` if it does not exist."""
        return self._find_one("id", habit_id)

    def get_habit_by_name(self, name: str) -> Optional[Habit]:
        """Return the habit with the given (case-insensitive) name, or ``None``."""
        return self._find_one("name", name.strip())

    def list_habits(self) -> List[Habit]:
        """Return all stored habits, ordered by id, including their completions."""
        rows = self._conn.execute("SELECT * FROM habits ORDER BY id").fetchall()
        return [self._row_to_habit(row) for row in rows]

    def delete_habit(self, habit_id: int) -> bool:
        """Delete a habit and (via ON DELETE CASCADE) all of its completions.

        :returns: True if a habit was deleted, False if the id was unknown.
        """
        with self._conn:
            cursor = self._conn.execute("DELETE FROM habits WHERE id = ?", (habit_id,))
        return cursor.rowcount > 0

    # ---------------------------------------------------------- completions
    def add_completion(self, habit_id: int, completed_at: datetime) -> None:
        """Store one check-off of the habit's task.

        Validation (one completion per period, no future dates) is the job of
        :meth:`habit.Habit.complete_task`, which should be called first.
        """
        with self._conn:
            self._conn.execute(
                "INSERT INTO completions (habit_id, completed_at) VALUES (?, ?)",
                (habit_id, completed_at.isoformat(timespec="seconds")),
            )

    def get_completions(self, habit_id: int) -> List[datetime]:
        """Return all check-off timestamps of a habit in chronological order."""
        rows = self._conn.execute(
            "SELECT completed_at FROM completions WHERE habit_id = ? "
            "ORDER BY completed_at",
            (habit_id,),
        ).fetchall()
        return [datetime.fromisoformat(row["completed_at"]) for row in rows]

    # -------------------------------------------------------------- helpers
    def _find_one(self, column: str, value) -> Optional[Habit]:
        # column is always a fixed name from this class, never user input
        row = self._conn.execute(
            "SELECT * FROM habits WHERE {} = ?".format(column), (value,)
        ).fetchone()
        return self._row_to_habit(row) if row else None

    def _row_to_habit(self, row: sqlite3.Row) -> Habit:
        return Habit(
            habit_id=row["id"],
            name=row["name"],
            description=row["description"],
            periodicity=Periodicity(row["periodicity"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            completions=self.get_completions(row["id"]),
        )
