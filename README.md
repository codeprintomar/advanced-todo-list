# Advanced To-Do List

A desktop task manager for Windows, built with Python and PyQt5. Sign in with
your own account, keep tasks in categories, give them an importance, attach
reminders, and export the list to Excel or PDF.

Everything is offline. Accounts, tasks and pictures stay in a folder on your
machine, and the interface ships its own icons and fonts, so nothing is
downloaded while the app runs.

## What it does

- **Accounts.** One or more local accounts, passwords stored as bcrypt hashes.
- **Tasks.** Text, category, importance (none / low / medium / high), done flag.
- **Reminders.** Pick a date and time; a desktop notification fires while the
  app is running. Reminders are stored per task.
- **Views.** All tasks, Today (reminders due today), Upcoming (later reminders),
  Completed, plus one view per category.
- **Search.** Matches task text, category names, and `#tags` exactly.
- **Categories.** Created from the tasks you write, or added up front.
- **Profile picture.** Any image, kept inside the app's data folder.
- **Export.** Excel (styled sheet, frozen header, filters) and PDF (rendered by
  Qt's text engine, so Arabic comes out shaped and right to left).
- **Toggl Track.** Opens the Toggl desktop app; the path is found automatically
  and can be set by hand in Settings.
- **Two themes.** Midnight (dark navy) and Daylight (light), in the CodePrint
  palette.
- **Two languages.** English and Arabic, one at a time, with the whole window
  switching direction. The app never mixes them.

## Run from source

```bash
python -m pip install -r requirements.txt
python main.py
```

## Build the Windows executable

The build runs on GitHub Actions (`.github/workflows/build-windows.yml`): it
installs the dependencies, runs the smoke test, builds a single-file EXE with
PyInstaller, launches that EXE, saves screenshots of the real windows into
`proof/`, and publishes the EXE as a release.

To build locally on Windows:

```bash
python -m pip install -r requirements.txt pyinstaller==6.11.1
pyinstaller --noconfirm --clean AdvancedTodoList.spec
```

The result is `dist\AdvancedTodoList.exe`: one file, no console window, no
Python needed on the machine that runs it.

## Where your data lives

`%APPDATA%\AdvancedTodoList\` on Windows (`~/.local/share/AdvancedTodoList` on
Linux and macOS), containing:

| File | What it holds |
| --- | --- |
| `users.json` | accounts and password hashes |
| `tasks_<user>.json` | that user's tasks and categories |
| `settings.json` | language, theme, Toggl path, last user |
| `avatars/` | profile pictures |

Files from the older single-file version (`users.json`, `tasks_*.json` next to
the program) are copied in on first run.

## Project layout

```
main.py                  entry point, window controller, screenshot self-test
todoapp/config.py        paths and app metadata
todoapp/i18n.py          every string, English and Arabic
todoapp/theme.py         palettes and the stylesheet
todoapp/icons.py         bundled SVG icons, recoloured at runtime
todoapp/storage.py       accounts, tasks, settings (atomic writes)
todoapp/widgets.py       task rows, chips, avatar, empty states
todoapp/login.py         sign-in window
todoapp/main_window.py   the main window
todoapp/dialogs.py       reminder, profile picture, settings, confirmations
todoapp/export.py        Excel and PDF export
todoapp/toggl.py         finding and launching Toggl Track
assets/                  icons, logo, app.ico, Tajawal font
tests/smoke.py           headless checks of accounts, tasks, exports
tools/make_assets.py     regenerates the icons and the .ico
```

## Tests

```bash
QT_QPA_PLATFORM=offscreen python tests/smoke.py
```

The smoke test creates accounts, adds and completes tasks, fires a due
reminder, filters by hashtag, writes both export formats, opens each dialog,
and switches theme and language.

## Self-test screenshots

```bash
AdvancedTodoList.exe --selftest proof
```

Renders the sign-in window and the main window (English/dark, Arabic/light)
from the running executable and saves them as PNGs. The CI build uses this to
prove the shipped EXE renders.

## Third-party notices

The bundled Tajawal font is licensed under the SIL Open Font License 1.1, see
`LICENSE-fonts.txt`.
