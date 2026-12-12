"""Interactive command line interface (menu loop) of the habit tracker.

:class:`HabitTrackerCLI` is the only module that talks to the user. It uses
:class:`db.DatabaseManager` for storage, :class:`habit.Habit` for the rules
and :mod:`analytics` for every calculation. Input and output functions can
be injected, so the tests can drive the menu with scripted answers.
"""

from datetime import date, datetime
from typing import Callable, List, Optional

import analytics
from db import DatabaseManager, DuplicateHabitError
from fixtures import seed_database
from habit import Habit, Periodicity


class HabitTrackerCLI:
    """Menu-driven user interface.

    :param db: database manager used for persistence.
    :param input_fn: reads user input (default ``input``).
    :param output_fn: prints output (default ``print``).
    :param today: fixed "today" for analyses; defaults to the real date.
    """

    def __init__(self, db: DatabaseManager, input_fn: Callable[[str], str] = input,
                 output_fn: Callable[[str], None] = print, today: Optional[date] = None) -> None:
        self.db = db
        # strip the byte-order mark some shells (e.g. PowerShell) add to piped input
        self.ask = lambda prompt: input_fn(prompt).lstrip("﻿").strip()
        self.say = output_fn
        self._today = today
        self.options = [
            ("1", "Create a new habit", self.create_habit),
            ("2", "Check off a habit (complete its task)", self.complete_habit),
            ("3", "Delete a habit", self.delete_habit),
            ("4", "List all habits", self.list_habits),
            ("5", "List habits by periodicity", self.list_by_periodicity),
            ("6", "Show habit details", self.show_details),
            ("7", "Longest streak of all habits", self.longest_streak_all),
            ("8", "Longest streak of one habit", self.longest_streak_one),
            ("9", "Habits I struggled with most last month", self.struggles_last_month),
            ("10", "Load example data (5 predefined habits)", self.load_examples),
        ]

    @property
    def today(self) -> date:
        """The date used as "today" in analyses."""
        return self._today or date.today()

    # ----------------------------------------------------------- main loop
    def run(self) -> None:
        """Show the menu until the user chooses 0 (or the input ends)."""
        self.say("Welcome! Habits are stored in '{}'.".format(self.db.db_path))
        actions = {key: action for key, _, action in self.options}
        while True:
            self.say("\n================ HABIT TRACKER ================")
            for key, label, _ in self.options + [("0", "Exit", None)]:
                self.say("{:>2}  {}".format(key, label))
            self.say("===============================================")
            try:
                choice = self.ask("Choose an option: ")
            except (EOFError, KeyboardInterrupt):
                choice = "0"
            if choice == "0":
                self.say("Goodbye - keep your streaks alive!")
                return
            if choice in actions:
                actions[choice]()
            else:
                self.say("Invalid choice, please enter a number from the menu.")

    # ------------------------------------------------------------ helpers
    @staticmethod
    def _unit(habit: Habit, n: Optional[int] = None) -> str:
        """Return 'day'/'week', or e.g. '3 days' when a number is given."""
        word = "day" if habit.periodicity is Periodicity.DAILY else "week"
        return word if n is None else "{} {}{}".format(n, word, "" if n == 1 else "s")

    def _print_table(self, habits: List[Habit]) -> None:
        row = "{:>3}  {:<22} {:<7} {:>7} {:>7}  {}"
        self.say(row.format("ID", "Name", "Period", "Current", "Longest", "Done this period?"))
        for h in habits:
            self.say(row.format(h.habit_id, h.name[:22], h.periodicity.value,
                                analytics.current_streak(h, self.today), analytics.longest_streak(h),
                                "yes" if h.is_completed_in_period(self.today) else "no"))

    def _pick_habit(self) -> Optional[Habit]:
        """Show all habits and let the user choose one by id or name."""
        habits = analytics.get_all_habits(self.db.list_habits())
        if not habits:
            self.say("You have no habits yet. Create one with option 1.")
            return None
        self._print_table(habits)
        answer = self.ask("Habit id or name: ")
        habit = self.db.get_habit(int(answer)) if answer.isdigit() else self.db.get_habit_by_name(answer)
        if habit is None:
            self.say("No habit found for {!r}.".format(answer))
        return habit

    # ------------------------------------------------------------ actions
    def create_habit(self) -> None:
        """Menu 1: ask for name, description and periodicity, then save the habit."""
        name = self.ask("Habit name (task to do): ")
        if not name:
            self.say("The name must not be empty.")
            return
        description = self.ask("Short description (optional): ")
        while True:
            try:
                periodicity = Periodicity.parse(self.ask("Periodicity [daily/weekly]: "))
                break
            except ValueError as error:
                self.say(str(error))
        try:
            self.say("Created habit {}.".format(self.db.create_habit(Habit(name, periodicity, description))))
        except DuplicateHabitError as error:
            self.say(str(error))

    def complete_habit(self) -> None:
        """Menu 2: check off a habit now, or at an earlier date and time."""
        habit = self._pick_habit()
        if habit is None:
            return
        when = self.ask("When? Press Enter for now, or type YYYY-MM-DD [HH:MM]: ")
        try:
            timestamp = datetime.fromisoformat(when) if when else datetime.now()
            recorded = habit.complete_task(timestamp)
        except ValueError as error:
            self.say("Not recorded: {}".format(error))
            return
        if not recorded:
            self.say("'{}' was already completed in that {}.".format(habit.name, self._unit(habit)))
            return
        self.db.add_completion(habit.habit_id, timestamp)
        self.say("Well done! '{}' checked off. Current streak: {}.".format(
            habit.name, self._unit(habit, analytics.current_streak(habit, self.today))))

    def delete_habit(self) -> None:
        """Menu 3: delete a habit and its whole history after confirmation."""
        habit = self._pick_habit()
        if habit is None:
            return
        if self.ask("Delete '{}' and all its history? [y/N]: ".format(habit.name)).lower() != "y":
            self.say("Nothing deleted.")
            return
        self.db.delete_habit(habit.habit_id)
        self.say("Deleted '{}'.".format(habit.name))

    def list_habits(self) -> None:
        """Menu 4: list all currently tracked habits."""
        habits = analytics.get_all_habits(self.db.list_habits())
        if habits:
            self._print_table(habits)
        else:
            self.say("You have no habits yet.")

    def list_by_periodicity(self) -> None:
        """Menu 5: list only the daily or only the weekly habits."""
        try:
            periodicity = Periodicity.parse(self.ask("Which periodicity? [daily/weekly]: "))
        except ValueError as error:
            self.say(str(error))
            return
        habits = analytics.filter_habits_by_periodicity(self.db.list_habits(), periodicity)
        if habits:
            self._print_table(habits)
        else:
            self.say("No {} habits.".format(periodicity.value))

    def show_details(self) -> None:
        """Menu 6: show all information and statistics of one habit."""
        habit = self._pick_habit()
        if habit is None:
            return
        last = habit.last_completed()
        details = [
            ("Description", habit.description or "-"),
            ("Created at", "{:%Y-%m-%d %H:%M}".format(habit.created_at)),
            ("Completions", len(habit.completions)),
            ("Last completed", "{:%Y-%m-%d %H:%M}".format(last) if last else "never"),
            ("Current streak", self._unit(habit, analytics.current_streak(habit, self.today))),
            ("Longest streak", self._unit(habit, analytics.longest_streak(habit))),
            ("Done this period", "yes" if habit.is_completed_in_period(self.today) else "no"),
        ]
        self.say("\n{}".format(habit))
        for label, value in details:
            self.say("  {:<16}: {}".format(label, value))

    def longest_streak_all(self) -> None:
        """Menu 7: the longest streak over all habits."""
        best = analytics.get_longest_streak_all(self.db.list_habits())
        if best is None:
            self.say("You have no habits yet.")
        else:
            self.say("Your longest streak ever: {} with '{}'.".format(self._unit(best[0], best[1]), best[0].name))

    def longest_streak_one(self) -> None:
        """Menu 8: the longest streak of one chosen habit."""
        habit = self._pick_habit()
        if habit is not None:
            streak = analytics.get_longest_streak_for_habit(self.db.list_habits(), habit.habit_id)
            self.say("Longest streak of '{}': {}.".format(habit.name, self._unit(habit, streak)))

    def struggles_last_month(self) -> None:
        """Menu 9: rank habits by missed periods in the previous calendar month."""
        start, end = analytics.previous_month(self.today)
        ranking = analytics.rank_struggles(self.db.list_habits(), start, end)
        if not ranking:
            self.say("No habits existed in {:%B %Y}.".format(start))
            return
        self.say("Struggles in {:%B %Y} (worst first):".format(start))
        for habit, missed, rate in ranking:
            self.say("  {:<22} missed {:<10} completion rate {:>5.0%}".format(
                habit.name[:22], self._unit(habit, missed), rate))

    def load_examples(self) -> None:
        """Menu 10: insert the 5 predefined habits with 4 weeks of tracking data."""
        added = seed_database(self.db)
        if not added:
            self.say("The example habits are already loaded.")
            return
        self.say("Loaded {} example habits with 4 weeks of tracking data:".format(len(added)))
        for habit in added:
            self.say("  - {}".format(habit))
