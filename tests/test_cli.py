"""Tests that drive the interactive menu with scripted user input."""

from datetime import date

from cli import HabitTrackerCLI


def run_cli(db, answers, today=date(2026, 10, 15)):
    """Run the menu with the given answers and return everything it printed."""
    replies = iter(answers)
    printed = []
    HabitTrackerCLI(db, input_fn=lambda _prompt: next(replies),
                    output_fn=printed.append, today=today).run()
    return "\n".join(printed)


def test_create_check_off_and_delete(db):
    out = run_cli(db, ["1", "Meditate", "10 minutes", "monthly", "daily",
                       "2", "Meditate", "",
                       "2", "1", "",
                       "0"])
    assert "Unknown periodicity" in out
    assert "Created habit #1 Meditate (daily)" in out
    assert "checked off" in out
    assert "already completed in that day" in out
    assert len(db.get_habit(1).completions) == 1

    out = run_cli(db, ["3", "1", "y", "0"])
    assert "Deleted 'Meditate'" in out
    assert db.list_habits() == []


def test_backdated_completion(db):
    run_cli(db, ["1", "Run", "", "weekly", "0"])
    habit = db.get_habit(1)
    out = run_cli(db, ["2", "1", "2000-01-01", "0"])
    assert "Not recorded" in out
    assert db.get_habit(1).completions == habit.completions == []


def test_analytics_menu_on_example_data(seeded_db):
    out = run_cli(seeded_db, ["5", "weekly", "7", "8", "2", "9", "0"])
    assert "Clean the flat" in out and "Call parents" in out
    assert "28 days with 'Brush teeth'" in out
    assert "Longest streak of 'Read 20 pages': 10 days" in out
    assert "Struggles in September 2026" in out


def test_invalid_menu_choice(db):
    assert "Invalid choice" in run_cli(db, ["42", "0"])


def test_end_of_input_exits_cleanly(db):
    def no_more_input(_prompt):
        raise EOFError
    printed = []
    HabitTrackerCLI(db, input_fn=no_more_input, output_fn=printed.append).run()
    assert "Goodbye" in printed[-1]
