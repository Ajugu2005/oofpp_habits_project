# Habit Tracker

A command-line habit tracker written in Python for the IU course
*Object Oriented and Functional Programming with Python (DLBDSOOFPP01)*.

You define **daily** or **weekly** habits, check them off when you complete the
task, and the app shows your streaks and which habits you struggled with last
month. Habits are stored in a local SQLite database, so nothing is lost
between sessions.

| Part | File | Paradigm |
|------|------|----------|
| Habit and periodicity (domain model and rules) | `habit.py` | object-oriented |
| Database access (all SQL) | `db.py` | object-oriented |
| Analytics (streaks, filters, struggle report) | `analytics.py` | functional |
| Interactive menu | `cli.py` | object-oriented |
| 5 predefined habits with 4 weeks of data | `fixtures.py` | |
| Program start | `main.py` | |
| Unit tests (57) | `tests/` | pytest |

---

## 1. Installation

You need **Python 3.7 or newer**. Check this in a terminal:

```
python --version
```

(On Windows, use `py` instead of `python` if `python` is not found.)

Download the project and install the test tool:

```
git clone https://github.com/Ajugu2005/oofpp_habits_project.git
cd oofpp_habits_project
pip install -r requirements.txt
```

Without git, click **Code → Download ZIP** on GitHub, unzip the folder, and
open a terminal inside it. The app itself only uses Python's standard
library; `requirements.txt` only installs `pytest` for the tests.

## 2. Starting the app

```
python main.py --demo      # start with the 5 example habits (recommended first time)
python main.py             # start normally
python main.py --db my.db  # use another database file
python main.py --help      # show these options
```

The app shows a menu. **Type the number of an option and press Enter.**

```
================ HABIT TRACKER ================
 1  Create a new habit
 2  Check off a habit (complete its task)
 3  Delete a habit
 4  List all habits
 5  List habits by periodicity
 6  Show habit details
 7  Longest streak of all habits
 8  Longest streak of one habit
 9  Habits I struggled with most last month
10  Load example data (5 predefined habits)
 0  Exit
===============================================
Choose an option:
```

Your habits are saved in `habits.db` in the project folder. Type `0` to exit.

## 3. Step-by-step tour in the terminal

All output below is real output from the app. The menu that appears after
every step is left out.

### List all habits (option 4)

```
Choose an option: 4
 ID  Name                   Period  Current Longest  Done this period?
  1  Brush teeth            daily         0      28  no
  2  Read 20 pages          daily         0      10  no
  3  Drink 2L of water      daily         0       7  no
  4  Clean the flat         weekly        4       4  no
  5  Call parents           weekly        1       2  no
```

*Current* is the streak that is still running, *Longest* is the best streak
ever, and the last column shows whether the habit is already done in the
current day or week.

### Create a new habit (option 1)

Enter a name, an optional description, and `daily` or `weekly` (`d` or `w`
also works). Each name can only be used once.

```
Choose an option: 1
Habit name (task to do): Meditate
Short description (optional): 10 minutes of breathing
Periodicity [daily/weekly]: daily
Created habit #6 Meditate (daily).
```

### Complete a task: check off a habit (option 2)

Choose the habit by its **ID or name**. Press **Enter** to record it *now*, or
type a past date (`YYYY-MM-DD` or `YYYY-MM-DD HH:MM`) if you forgot to check
it off.

```
Choose an option: 2
Habit id or name: Meditate
When? Press Enter for now, or type YYYY-MM-DD [HH:MM]:
Well done! 'Meditate' checked off. Current streak: 1 day.
```

Rules for completing a task:

- A daily habit must be checked off **once per calendar day**, a weekly habit
  **once per week (Monday to Sunday)**. A second check-off in the same period
  is not needed and is ignored:
  ```
  'Call parents' was already completed in that week.
  ```
- If a whole day or week passes without a check-off, the habit is **broken**
  and the current streak starts again at 0.
- The streak stays alive until the current period is over: a daily habit done
  yesterday but not yet today keeps its streak.
- Check-offs in the future or before the habit was created are refused.

### Analyse your habits (options 5 to 9)

```
Choose an option: 5
Which periodicity? [daily/weekly]: weekly
 ID  Name                   Period  Current Longest  Done this period?
  4  Clean the flat         weekly        4       4  no
  5  Call parents           weekly        1       2  no

Choose an option: 6
Habit id or name: 2
#2 Read 20 pages (daily)
  Description     : Read at least 20 pages of a book
  Created at      : 2026-11-02 07:00
  Completions     : 26
  Last completed  : 2026-11-29 21:00
  Current streak  : 0 days
  Longest streak  : 10 days
  Done this period: no

Choose an option: 7
Your longest streak ever: 28 days with 'Brush teeth'.

Choose an option: 8
Habit id or name: 4
Longest streak of 'Clean the flat': 4 weeks.

Choose an option: 9
Struggles in November 2026 (worst first):
  Call parents           missed 1 week     completion rate   75%
  Drink 2L of water      missed 7 days     completion rate   76%
  Read 20 pages          missed 3 days     completion rate   90%
  Brush teeth            missed 1 day      completion rate   97%
  Clean the flat         missed 0 weeks    completion rate  100%
```

Option 9 looks at the previous calendar month and only counts days or weeks
that are already over.

### Delete a habit (option 3)

The habit and all its check-offs are removed after you confirm with `y`.

```
Choose an option: 3
Habit id or name: Meditate
Delete 'Meditate' and all its history? [y/N]: y
Deleted 'Meditate'.
```

## 4. Predefined habits and example data

`python main.py --demo` (or menu option 10) loads five habits with 28 days of
tracking data covering the last four complete weeks:

| Habit | Periodicity | Example data | Longest streak |
|-------|-------------|--------------|----------------|
| Brush teeth | daily | every day | 28 days |
| Read 20 pages | daily | 2 days missed | 10 days |
| Drink 2L of water | daily | 6 days missed | 7 days |
| Clean the flat | weekly | every week | 4 weeks |
| Call parents | weekly | week 3 missed | 2 weeks |

The unit tests use the same data with a fixed start date (Monday 2026-09-07)
as their **test fixture**, so the expected results never change.

## 5. Running the tests

```
python -m pytest        # short summary: 57 passed
python -m pytest -v     # one line per test
```

| File | Tests |
|------|-------|
| `tests/test_habit.py` | periods, check-off rules, validation |
| `tests/test_analytics.py` | all analytics functions on the 4-week fixture |
| `tests/test_db.py` | SQLite storage (in-memory database), cascade delete, reopening a file |
| `tests/test_cli.py` | the menu, driven with scripted input |

## 6. How it works

```
you ──> cli.py ──> habit.py       rules: one check-off per period, validation
          ├──────> db.py ───────> habits.db (SQLite)
          └──────> analytics.py   pure functions on lists of Habit objects
```

- `cli.py` is the only module that reads input or prints output.
- `db.py` is the only module that contains SQL.
- `analytics.py` never changes its input and has no side effects. It turns
  every check-off into a period number (day number or week number), so two
  periods are consecutive when their numbers differ by 1. `reduce` then folds
  these numbers into streak lengths.

Database tables:

```sql
habits(id INTEGER PRIMARY KEY, name TEXT UNIQUE, description TEXT,
       periodicity TEXT CHECK (periodicity IN ('daily','weekly')), created_at TEXT)
completions(id INTEGER PRIMARY KEY,
            habit_id INTEGER REFERENCES habits(id) ON DELETE CASCADE, completed_at TEXT)
```

The backend can also be used from Python code:

```python
from datetime import datetime
from db import DatabaseManager
from habit import Habit
import analytics

with DatabaseManager("habits.db") as db:
    habit = db.create_habit(Habit("Stretch", "daily"))
    if habit.complete_task(datetime.now()):
        db.add_completion(habit.habit_id, habit.last_completed())
    print(analytics.get_longest_streak_all(db.list_habits()))
```
