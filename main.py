"""Entry point of the habit tracker.

Usage::

    python main.py                 # uses habits.db in the current folder
    python main.py --db other.db   # uses another database file
    python main.py --demo          # loads the 5 example habits first
"""

import argparse

from cli import HabitTrackerCLI
from db import DEFAULT_DB_PATH, DatabaseManager
from fixtures import seed_database


def main() -> None:
    """Parse command line options and start the interactive menu."""
    parser = argparse.ArgumentParser(description="Track your daily and weekly habits.")
    parser.add_argument("--db", default=DEFAULT_DB_PATH,
                        help="SQLite database file (default: %(default)s)")
    parser.add_argument("--demo", action="store_true",
                        help="load the 5 predefined example habits before starting")
    args = parser.parse_args()

    with DatabaseManager(args.db) as db:
        if args.demo:
            seed_database(db)
        HabitTrackerCLI(db).run()


if __name__ == "__main__":
    main()
