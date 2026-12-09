# Advanced To-Do List

A task manager for Windows, made by CodePrint. Plans the day, keeps the list in
order, and reminds you before things are due.

## Download

**[Download Advanced To-Do List for Windows](https://github.com/codeprintomar/advanced-todo-list/releases/latest)**

One file, `AdvancedTodoList.exe`. Windows 10 or 11, 64-bit. Nothing to install:
download it, put it anywhere you like, and double-click it.

Windows will show a SmartScreen warning the first time, because the file is not
code-signed. That warning is about the missing signature, not about the program.
Click **More info**, then **Run anyway**.

If you would rather not sign in to GitHub to fetch it, the same build is here:
[AdvancedTodoList.exe on Google Drive](https://drive.google.com/file/d/1yRqMJIDenFR8F9xjmbJxqyLcWCuwvt6E/view)

## What it does

Your account, your tasks and your pictures stay on your own machine. The app
ships its own icons and fonts and never calls out to the internet while it runs.

- **Your own account.** Sign in with a username and password. Passwords are
  stored as bcrypt hashes, never in plain text.
- **Tasks.** Title, category, importance (none, low, medium or high), notes, and
  a star for the few things that matter most.
- **Steps inside a task.** Break a task into steps, tick them as you go, and the
  task ticks itself when the last step is done.
- **Calendar.** A real month view, Saturday first, with a coloured dot for every
  day that has work. Pick a day and its list sits beside it, ready to add to.
- **Reminders.** One or many per task. A desktop notification fires while the
  app is open.
- **Repeat.** Daily, weekly, monthly or yearly, so the regular things come back
  without being retyped.
- **Home screen groups.** Today, Overdue, Upcoming and Done today, each one
  folds away, with a sort menu (due date, date created, name, manual) and a
  category chip row that filters the page.
- **Views.** All tasks, Calendar, Progress, Focus, Toggl time, Today, Upcoming,
  Completed, and one view per category.
- **Focus clock.** Start it on a task, pause it, stop it. Sessions of a minute or
  more are kept with the task name and a running total.
- **Progress.** A daily goal, the last seven days, a twelve-week heat map, the
  day streak, and what is still open.
- **Search.** Matches the text, the category, and `#tags` exactly.
- **Export.** Excel (styled sheet, frozen header, filters) and PDF. Arabic comes
  out shaped and right to left in both.
- **Toggl Track.** Opens the Toggl desktop app when you want to time a task, and
  the Toggl page reads your own time entries: totals for today, this week and
  the last thirty days, by day and by task. Paste an API token in Settings and
  it is kept in its own file on your machine. Only the time-entry endpoint is
  used and every report is worked out in the app, so the account's small monthly
  report allowance is never touched. The free plan allows 30 requests an hour;
  the page says so plainly when that runs out, shows when it last pulled, and
  has a manual refresh.
- **Two themes, two languages.** Midnight (dark navy) and Daylight (light) in
  the CodePrint palette, in English or Arabic, one at a time, with the whole
  window switching direction.

## Keyboard

| Key | What it does |
| --- | --- |
| `Ctrl+N` | New task: puts the cursor in the box at the bottom |
| `Ctrl+F` | Search |
| `Ctrl+1` … `Ctrl+8` | All tasks, Calendar, Progress, Focus, Toggl time, Today, Upcoming, Completed |
| `Ctrl+Shift+F` | Start or stop the focus clock |
| `F5` | Refresh the page (pulls from Toggl when you are on that page) |
| `Ctrl+E` | Export menu |
| `Ctrl+,` | Settings |
| `Esc` | Clear the search |

## Run from source

Python 3.9 or newer (the Windows build uses 3.11).

```bash
python -m pip install -r requirements.txt
python main.py
```

Useful flags:

```bash
python main.py --demo              # open with sample data
python main.py --lang ar           # start in Arabic
python main.py --theme light       # start in the light theme
python main.py --selftest out/     # render the screens to PNG and exit
```

The headless smoke test exercises the real windows:

```bash
QT_QPA_PLATFORM=offscreen python tests/smoke.py
```

## Build the Windows executable

The build runs on GitHub Actions
(`.github/workflows/build-windows.yml`) on a Windows runner: it installs the
dependencies, runs the smoke test, builds with PyInstaller, launches the
executable to prove it renders, and publishes the result as a release.

To build locally on Windows:

```bash
python -m pip install -r requirements.txt pyinstaller==6.11.1
pyinstaller --noconfirm --clean AdvancedTodoList.spec
```

The result is `dist/AdvancedTodoList.exe`.

## Where the data lives

Everything is per Windows user, under the app's own data folder
(`%APPDATA%\AdvancedTodoList`): `users.json` for accounts,
`tasks_<user>.json` for the tasks and categories, and `pictures/` for profile
pictures. Back those files up and you have backed up the app.

## Fonts

Tajawal is bundled for Arabic and Latin text. It is licensed under the SIL Open
Font License; see `LICENSE-fonts.txt`.

## Licence

The application code is Copyright CodePrint. All rights reserved.
