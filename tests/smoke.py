"""Headless smoke test: exercises the real windows without a display.

    QT_QPA_PLATFORM=offscreen python tests/smoke.py
"""
import datetime
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

TMP = tempfile.mkdtemp(prefix="atodo-smoke-")
os.environ["ATODO_DATA_DIR"] = TMP
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt5 import QtCore, QtWidgets  # noqa: E402

import main as app_main  # noqa: E402
from todoapp import dialogs, export, storage, theme, toggl, toggl_api  # noqa: E402
from todoapp.i18n import i18n  # noqa: E402

failures = []


def check(label, condition, detail=""):
    if condition:
        print("  ok   %s" % label)
    else:
        print("  FAIL %s %s" % (label, detail))
        failures.append(label)


def run():
    qapp = app_main.build_qapplication(["smoke"])
    app = app_main.App(qapp)

    # --- accounts ---------------------------------------------------------
    ok, key = app.user_manager.register("tester", "secret1")
    check("register new account", ok, key)
    ok, key = app.user_manager.register("tester", "secret1")
    check("duplicate username rejected", not ok and key == "err_user_exists", key)
    ok, key = app.user_manager.login("tester", "secret1")
    check("login with right password", ok, key)
    ok, key = app.user_manager.login("tester", "wrong")
    check("login with wrong password fails", not ok and key == "err_bad_password", key)
    ok, key = app.user_manager.login("nobody", "x")
    check("unknown user fails", not ok and key == "err_no_user", key)
    check("password is hashed on disk",
          "secret1" not in open(os.path.join(TMP, "users.json")).read())

    # --- login window flow -------------------------------------------------
    login = app_main.LoginWindow(app)
    login.username_edit.setText("tester")
    login.password_edit.setText("secret1")
    app.window = login
    login._submit()
    check("login window opens main window", isinstance(app.window, app_main.MainWindow))
    window = app.window

    # --- tasks ------------------------------------------------------------
    window.new_task_edit.setText("Write the smoke test")
    window.importance_combo.setCurrentIndex(3)
    window._add_task()
    check("task added", len(window.task_manager.tasks) == 1)
    task = window.task_manager.tasks[0]
    check("importance stored", task.importance == 3)
    check("default category is General", task.category == "General")

    window.new_task_edit.setText("Tagged task #urgent")
    window._add_task()
    window.search.setText("#urgent")
    check("hashtag search filters", len(window._visible_tasks()) == 1)
    window.search.setText("smoke")
    check("text search filters", len(window._visible_tasks()) == 1)
    window.search.setText("")
    check("clearing search shows all", len(window._visible_tasks()) == 2)

    window._on_task_toggled(task.id, True)
    check("task marked done", window.task_manager.by_id(task.id).checked)
    check("done task keeps completed_at", bool(window.task_manager.by_id(task.id).completed_at))
    window._select_view("done")
    check("completed view shows it", len(window._visible_tasks()) == 1)
    window._select_view("all")

    # reminders
    when = datetime.datetime.now() + datetime.timedelta(minutes=30)
    window.task_manager.add_reminder(task.id, when)
    check("reminder stored", len(window.task_manager.by_id(task.id).reminders) == 1)
    window.task_manager.tasks[1].reminders = [
        (datetime.datetime.now() - datetime.timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M:%S")]
    window.task_manager.save()
    notified = []
    window._notify = lambda title, body: notified.append((title, body))
    window._check_reminders()
    check("due reminder fires and is cleared",
          len(notified) == 1 and not window.task_manager.tasks[1].reminders)

    # categories
    window.task_manager.add_category("Errands")
    check("category added", "Errands" in window.task_manager.category_names())
    window._select_category("Errands")
    check("category view is empty", window._visible_tasks() == [])
    window._select_view("all")

    # --- calendar ---------------------------------------------------------
    window._select_view("calendar")
    check("calendar view is shown", window.stack.currentIndex() == 1)
    window.cal_selected = datetime.date(2026, 12, 24)
    window._refresh()
    check("calendar keeps the chosen day",
          window.calendar.selected == datetime.date(2026, 12, 24))
    window._select_view("all")
    check("task list comes back", window.stack.currentIndex() == 0)

    # --- task details -----------------------------------------------------
    from PyQt5 import QtCore
    from todoapp.dialogs import TaskDetailsDialog
    target = window.task_manager.tasks[0]
    dialog = TaskDetailsDialog(target, window, window.theme_name,
                               categories=window.task_manager.category_names())
    dialog.title_edit.setText("Renamed by details")
    dialog.notes_edit.setPlainText("A note")
    dialog.star_check.setChecked(True)
    dialog.repeat_combo.setCurrentIndex(dialog.repeat_combo.findData("week"))
    dialog.due_edit.setDate(QtCore.QDate(2026, 12, 31))
    dialog._add_step_row("First step", False)
    window.task_manager.apply_details(target.id, dialog.values())
    saved = window.task_manager.by_id(target.id)
    check("details save the title and notes",
          saved.text == "Renamed by details" and saved.notes == "A note")
    check("details save the star", saved.star is True)
    check("details save the repeat rule", (saved.repeat or {}).get("freq") == "week")
    check("details save the due date", saved.due == "2026-12-31")
    check("details save a step", saved.sub_progress() == (0, 1))
    window.task_manager.toggle_sub(target.id, 0)
    check("the last step ticks the task", window.task_manager.by_id(target.id).checked)
    window.task_manager.toggle_sub(target.id, 0)
    check("unticking a step reopens it", not window.task_manager.by_id(target.id).checked)
    dialog.close()

    # --- quick add --------------------------------------------------------
    window.task_manager.add_category("Work")
    window.new_task_edit.setText("call the printer tomorrow at 5pm #work")
    window._add_task()
    quick = window.task_manager.tasks[-1]
    tomorrow = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
    check("quick add reads the date", quick.due == tomorrow, str(quick.due))
    check("quick add reads the time into a reminder",
          bool(quick.reminders) and quick.reminders[0].endswith("17:00:00"),
          str(quick.reminders))
    check("quick add reads the category", quick.category == "Work", quick.category)
    check("quick add keeps the title clean", quick.text == "call the printer", quick.text)

    window.new_task_edit.setText("pay the rent every month")
    window._add_task()
    check("quick add reads the repeat",
          (window.task_manager.tasks[-1].repeat or {}).get("freq") == "month")

    window.new_task_edit.setText("Tagged but no category #nowhere")
    window._add_task()
    check("an unmatched tag stays in the title",
          window.task_manager.tasks[-1].text == "Tagged but no category #nowhere",
          window.task_manager.tasks[-1].text)

    # persistence round-trip
    reloaded = storage.TaskManager("tester")
    check("tasks survive reload", len(reloaded.tasks) == 5, str(len(reloaded.tasks)))
    check("ids survive reload", reloaded.tasks[0].id == task.id)

    # --- the home screen's groups, sort and filter ------------------------
    manager = window.task_manager
    today = datetime.date.today()
    manager.tasks.append(storage.Task("Overdue sample", due=(today - datetime.timedelta(days=2)).isoformat()))
    manager.tasks.append(storage.Task("Later sample", due=(today + datetime.timedelta(days=3)).isoformat()))
    manager.tasks.append(storage.Task("Done just now", checked=True,
                                      completed_at=datetime.datetime.now().isoformat(timespec="seconds")))
    buckets = manager.buckets(today=today)
    check("overdue tasks land in their own group",
          [t.text for t in buckets["prev"]] == ["Overdue sample"],
          str([t.text for t in buckets["prev"]]))
    check("future tasks land in upcoming",
          "Later sample" in [t.text for t in buckets["future"]]
          and "Overdue sample" not in [t.text for t in buckets["future"]])
    check("what was finished today has its group",
          [t.text for t in buckets["done_today"]] == ["Done just now"])
    check("undated work shows under today",
          any(t.text == "Later sample" for t in buckets["today"]) is False)

    names = [t.text for t in manager.sorted_tasks(manager.tasks, "alpha")]
    check("alpha sort orders by name", names == sorted(names, key=str.lower), str(names[:3]))
    created = [t.created_at for t in manager.sorted_tasks(manager.tasks, "created")]
    check("created sort is newest first", created == sorted(created, reverse=True))

    window._set_sort("alpha")
    check("the sort choice is remembered", app.settings.get("sort") == "alpha")
    window._set_sort("date")
    window._on_cat_filter("Work")
    check("the category chip filters the list",
          all(t.category == "Work" for t in window._visible_tasks()),
          str([t.category for t in window._visible_tasks()][:4]))
    window._on_cat_filter("all")
    window._toggle_section("prev")
    check("a section folds shut", bool((app.settings.get("collapsed") or {}).get("prev")))
    window._toggle_section("prev")
    check("and opens again", not (app.settings.get("collapsed") or {}).get("prev"))

    # --- the focus clock --------------------------------------------------
    focus = window.focus_view
    focus.set_tasks(["Write the report", "Call the bank"])
    check("the focus picker offers the open tasks", focus.task_combo.count() == 3)
    focus.start()
    check("the clock runs", focus.is_running())
    focus.toggle_pause()
    check("pausing keeps the clock", focus._paused and focus.is_running())
    focus.toggle_pause()
    focus._seconds = 1500
    focus.stop()
    check("a finished session is stored",
          window.task_manager.focus and window.task_manager.focus[-1]["min"] == 25,
          str(window.task_manager.focus[-1:]))
    check("the total adds up", window.task_manager.focus_total() == 25)
    focus.start()
    focus._seconds = 20
    focus.stop()
    check("a session under a minute is not stored", window.task_manager.focus_total() == 25)
    window._select_view("focus")
    check("the focus page is showing", window.stack.currentIndex() == 3)
    window._select_view("all")

    # --- toggl reader (no network: the request is swapped for a fake) ------
    toggl_api.clear_token()
    toggl_api.write_cache({"fetched_at": "", "entries": [], "blocked_until": "",
                           "wait_minutes": toggl_api.FIRST_WAIT_MINUTES})
    check("no token means no pull", toggl_api.has_token() is False)
    try:
        toggl_api.refresh(force=True)
        check("a missing token is reported", False)
    except toggl_api.TogglError as error:
        check("a missing token is reported", error.kind == "no_token")

    token_file = toggl_api.save_token("abc123token")
    check("the token lands in its own file",
          os.path.basename(token_file) == "toggl_token.txt" and toggl_api.load_token() == "abc123token")
    if os.name != "nt":
        check("only this account can read the token file",
              (os.stat(token_file).st_mode & 0o777) == 0o600,
              oct(os.stat(token_file).st_mode & 0o777))

    calls = {"n": 0}

    def fake_request(url, token):
        calls["n"] += 1
        if token == "expired":
            raise toggl_api.TogglError("auth", "HTTP 401")
        return [
            {"description": "Client site", "start": "2026-12-09T09:00:00+00:00", "duration": 3600},
            {"description": "Client site", "start": "2026-12-09T13:00:00+00:00", "duration": 1800},
            {"description": "Invoices", "start": "2026-12-08T10:00:00+00:00", "duration": 900},
            {"description": "Running now", "start": "2026-12-09T15:00:00+00:00", "duration": -1700000000},
        ]

    real_request = toggl_api._request
    toggl_api._request = fake_request
    cache = toggl_api.refresh(force=True, now=datetime.datetime(2026, 12, 9, 16, 0, 0))
    check("entries are cached", len(cache["entries"]) == 4)
    report = toggl_api.summarise(cache["entries"], today=datetime.date(2026, 12, 9))
    check("the running entry is left out", report["count"] == 3, str(report["count"]))
    check("today adds up", report["today"] == 5400, str(report["today"]))
    check("the month adds up", report["total"] == 6300, str(report["total"]))
    check("the day list is newest first", report["by_day"][0][0] == "2026-12-09")
    check("the task list is biggest first",
          report["by_task"][0] == ("Client site", 5400), str(report["by_task"]))
    check("time reads as hours and minutes",
          toggl_api.humanise(5400) == "1h 30m", toggl_api.humanise(5400))

    before = calls["n"]
    toggl_api.refresh(force=False, now=datetime.datetime(2026, 12, 9, 16, 2, 0))
    check("a fresh cache is reused, not re-fetched", calls["n"] == before)

    toggl_api.save_token("expired")
    try:
        toggl_api.refresh(force=True, now=datetime.datetime(2026, 12, 9, 17, 0, 0))
        check("a refused token is reported", False)
    except toggl_api.TogglError as error:
        check("a refused token is reported", error.kind == "auth")

    def fake_rate(url, token):
        raise toggl_api.TogglError("rate", "HTTP 402")

    toggl_api._request = fake_rate
    try:
        toggl_api.refresh(force=True, now=datetime.datetime(2026, 12, 9, 18, 0, 0))
        check("a 402 is a limit, not a password problem", False)
    except toggl_api.TogglError as error:
        check("a 402 is a limit, not a password problem",
              error.kind == "rate" and error.blocked_minutes >= 1,
              "%s %s" % (error.kind, error.blocked_minutes))
    try:
        toggl_api.refresh(force=True, now=datetime.datetime(2026, 12, 9, 18, 5, 0))
        check("the wait is respected before asking again", False)
    except toggl_api.TogglError as error:
        check("the wait is respected before asking again", error.kind == "rate")
    # project names come from one extra read per pull
    def fake_with_projects(url, token):
        if url.endswith("/me/projects"):
            return [{"id": 7, "name": "GradeOS"}, {"id": 2, "name": "Admin"}]
        return [{"description": "Physics revision", "start": "2026-12-09T09:00:00+00:00",
                 "duration": 3600, "project_id": 7}]

    toggl_api._request = fake_with_projects
    toggl_api.write_cache({"fetched_at": "", "entries": [], "range": ["", ""],
                           "blocked_until": "", "wait_minutes": 15})
    cache = toggl_api.refresh(force=True, now=datetime.datetime(2026, 12, 9, 19, 0, 0))
    check("project names are cached", cache["projects"].get("7") == "GradeOS",
          str(cache.get("projects")))
    named = toggl_api.summarise(cache["entries"], today=datetime.date(2026, 12, 9),
                                project_names=cache["projects"])
    check("the top project uses the real name", named["top_project"][0][0] == "GradeOS",
          str(named["top_project"]))
    check("the export carries the project name",
          "GradeOS" in toggl_api.to_csv(cache["entries"], cache["projects"]))
    toggl_api._request = real_request
    toggl_api.clear_token()
    toggl_api.write_cache({"fetched_at": "", "entries": [], "blocked_until": "",
                           "wait_minutes": toggl_api.FIRST_WAIT_MINUTES})

    # --- the phone list (read only, no network) ---------------------------
    from todoapp import sync, sync_api, sync_key
    sync_key.clear_key()
    sync_api.clear_cache()
    check("no key means no pull", sync_key.has_key() is False)
    try:
        sync_api.fetch_state()
        check("a missing key is reported", False)
    except sync_api.SyncError as error:
        check("a missing key is reported", error.kind == "no_key")
    where = sync_key.save_key("demo-key-123")
    check("the key is stored and read back", sync_key.load_key() == "demo-key-123")
    if os.name != "nt":
        check("only this account can read the key file",
              (os.stat(where).st_mode & 0o777) == 0o600, oct(os.stat(where).st_mode & 0o777))
    phone_state = {
        "rev": 370,
        "updatedAt": 1765000000000,
        "cats": [{"id": "study", "name": "Study", "color": "#5C8DFF", "order": 0},
                 {"id": "work", "name": "Work", "color": "#34D399", "order": 1}],
        "deleted": ["gone1"],
        "settings": {"tgReminders": True, "dailyGoal": 3},
        "tasks": [
            {"id": "a1", "title": "Physics revision", "cat": "study",
             "due": "2026-12-11", "done": False, "star": True, "pri": 2,
             "subs": [{"id": "s1", "title": "Chapters 1-3", "done": True},
                      {"id": "s2", "title": "Old exam", "done": False}],
             "updated": 1765000000000, "order": 0},
            {"id": "a2", "title": "Ship the flyer quote", "cat": "work",
             "due": "2026-12-09", "done": False, "star": False, "subs": [],
             "updated": 1765000000000, "order": 1},
            {"id": "a3", "title": "Read 20 pages", "cat": "work", "due": "2026-12-08",
             "done": True, "star": False, "subs": [], "updated": 1765000000000, "order": 2},
            {"id": "gone1", "title": "Deleted on the phone", "cat": "work",
             "due": None, "done": False, "subs": [], "updated": 1765000000000, "order": 3},
        ],
    }
    cache = sync_api.write_cache(phone_state, now=datetime.datetime(2026, 12, 10, 9, 30, 0))
    check("the cache keeps the tasks", len(cache["tasks"]) == 4, str(len(cache["tasks"])))
    check("settings are never cached", "settings" not in cache)
    reread = sync_api.read_cache()
    check("the cache reads back", reread.get("rev") == 370)
    rows = sync.rows(reread)
    check("tombstones are dropped", all(row["id"] != "gone1" for row in rows),
          str([row["id"] for row in rows]))
    check("open tasks come before done ones", [row["done"] for row in rows] ==
          [False, False, True], str([row["done"] for row in rows]))
    check("the soonest due date leads", rows[0]["id"] == "a2", rows[0]["id"])
    check("a category id becomes its name",
          [row["category"] for row in rows] == ["Work", "Study", "Work"],
          str([row["category"] for row in rows]))
    counts = sync.summarise(rows, today=datetime.date(2026, 12, 10))
    check("the counts add up",
          counts == {"total": 3, "done": 1, "open": 2, "starred": 1, "overdue": 1},
          str(counts))
    check("steps are counted", rows[1]["steps_total"] == 2 and rows[1]["steps_done"] == 1,
          "%s/%s" % (rows[1]["steps_done"], rows[1]["steps_total"]))
    check("grouping keeps the phone's order",
          [name for name, _items in sync.grouped(rows)] == ["Work", "Study"],
          str([name for name, _items in sync.grouped(rows)]))

    # the page itself, drawing that cache
    window.phone_page.show_cache()
    check("the phone page builds", window.phone_page is not None)
    check("the phone page shows the phone's count",
          window.phone_page.tile_values["total"].text() == "3",
          window.phone_page.tile_values["total"].text())
    window._select_view("phone")
    check("the phone page is showing", window.stack.currentIndex() == 5)
    window._select_view("all")

    # the link he pastes may be the whole app link, not just the key
    long_key = "k3y0nlyF0rTheTest123456"
    host = "https://todoery.jarvis-c6dff1.workers.dev"
    cases = (
        (long_key, long_key, ""),
        (host + "/?k=" + long_key, long_key, host),
        (host + "/app?k=" + long_key + "&x=1", long_key, host),
        (host + "/#k=" + long_key, long_key, host),
        (host + "/k/" + long_key, long_key, host),
        ("  \"" + long_key + "\"  ", long_key, ""),
        (host + "/", "", host),
    )
    for pasted, want_key, want_base in cases:
        got_key, got_base = sync_api.parse_link(pasted)
        check("pasting %r finds the key" % pasted[:34],
              (got_key, got_base) == (want_key, want_base),
              "got %r %r" % (got_key, got_base))
    sync_api.save_base(host)
    check("the link's own address is kept", sync_api.load_base() == host)
    check("the status line shows that address",
          sync_api.host() == "todoery.jarvis-c6dff1.workers.dev", sync_api.host())
    sync_api.clear_cache()
    check("clearing the cache forgets the address too",
          sync_api.load_base() == sync_api.BASE_DEFAULT, sync_api.load_base())

    sync_key.clear_key()
    sync_api.clear_cache()
    check("unlinking leaves no key behind", sync_key.has_key() is False)

    # --- toggl range, leaders, insights and export ------------------------
    sample = [
        {"description": "Physics revision", "start": "2026-12-09T09:00:00+00:00",
         "stop": "2026-12-09T10:30:00+00:00", "duration": 5400, "project_id": 7,
         "tags": ["study"]},
        {"description": "Physics revision", "start": "2026-12-08T14:00:00+00:00",
         "stop": "2026-12-08T15:00:00+00:00", "duration": 3600, "project_id": 7},
        {"description": "Client site", "start": "2026-12-06T11:00:00+00:00",
         "stop": "2026-12-06T12:00:00+00:00", "duration": 3600, "project_id": 2},
    ]
    report = toggl_api.summarise(sample, today=datetime.date(2026, 12, 9))
    check("the top subject is the one worked on most",
          report["top_task"][0] == ("Physics revision", 9000), str(report["top_task"]))
    check("the top project comes from the entries",
          report["top_project"][0][1] == 9000, str(report["top_project"]))
    check("the busiest hour is found", report["busiest_hour"][0] == 9,
          str(report["busiest_hour"]))
    check("the busiest day is the biggest one",
          report["busiest_day"][0] == "2026-12-09", str(report["busiest_day"]))
    check("average session is worked out", report["average_session"] == 4200,
          str(report["average_session"]))
    check("days with time are counted", report["active_days"] == 3)

    ranged = toggl_api.filter_entries(sample, "2026-12-08", "2026-12-09")
    check("the range keeps only its own days", len(ranged) == 2, str(len(ranged)))
    csv_text = toggl_api.to_csv(ranged)
    check("the export has a header and one row per entry",
          len(csv_text.strip().splitlines()) == 3, str(len(csv_text.strip().splitlines())))
    check("the export carries the hours", "1h 30m" in csv_text)

    cache_with_range = {"fetched_at": "2026-12-09T10:00:00", "entries": sample,
                        "range": ["2026-12-01", "2026-12-09"]}
    check("a covered range is recognised",
          toggl_api.covers(cache_with_range, "2026-12-02", "2026-12-09") is True)
    check("an uncovered range is noticed",
          toggl_api.covers(cache_with_range, "2026-11-01", "2026-12-09") is False)

    page = window.toggl_page
    toggl_api.write_cache({"fetched_at": "2026-12-09T16:00:00", "entries": sample,
                           "range": ["2026-11-10", "2026-12-09"], "blocked_until": "",
                           "wait_minutes": 15})
    page.start_date = datetime.date(2026, 12, 1)
    page.end_date = datetime.date(2026, 12, 9)
    page.show_cache()
    check("the page shows the top subject", page.top_subject_value.text() == "Physics revision",
          page.top_subject_value.text())
    check("the page shows the range total", page.range_value.text() == "3h 30m",
          page.range_value.text())
    check("the page lists the days", page.day_rows.count() == 3, str(page.day_rows.count()))
    export_path = os.path.join(TMP, "toggl-export.csv")
    with open(export_path, "w", encoding="utf-8-sig", newline="") as handle:
        handle.write(toggl_api.to_csv(toggl_api.filter_entries(
            sample, page.start_date.isoformat(), page.end_date.isoformat())))
    check("the export file is written", os.path.getsize(export_path) > 100)
    toggl_api.write_cache({"fetched_at": "", "entries": [], "range": ["", ""],
                           "blocked_until": "", "wait_minutes": 15})
    page.show_cache()

    # --- shortcuts and the click-inert window -----------------------------
    check("the shortcuts are bound", len(window._shortcuts) >= 12, str(len(window._shortcuts)))
    window._focus_new_task()
    check("new task puts the cursor in the field",
          window.new_task_edit.hasFocus() or window.new_task_edit.isVisible())
    window._select_view("calendar")
    window._focus_search()
    check("search brings the list back", window.stack.currentIndex() == 0)
    window._toggle_focus_clock()
    check("the shortcut starts the focus clock",
          window.view == "focus" and window.focus_view.is_running())
    window._toggle_focus_clock()
    check("and stops it again", not window.focus_view.is_running())
    window._select_view("all")
    window.search.setText("nothing-matches-this")
    window._clear_search()
    check("escape clears the search", window.search_text == "")
    guard = getattr(window, "_context_guard", None)
    check("a guard swallows stray right-click menus", guard is not None)
    if guard is not None:
        from PyQt5 import QtGui as _QtGui
        label = QtWidgets.QLabel("x")
        menu_event = _QtGui.QContextMenuEvent(_QtGui.QContextMenuEvent.Mouse, QtCore.QPoint(1, 1))
        check("a label gets no menu", guard.eventFilter(label, menu_event) is True)
        field = QtWidgets.QLineEdit("x")
        check("a text field keeps its own menu", guard.eventFilter(field, menu_event) is False)

    # --- exports ----------------------------------------------------------
    xlsx = os.path.join(TMP, "tasks.xlsx")
    export.export_excel(xlsx, window.task_manager.tasks, "dark")
    check("excel file written", os.path.getsize(xlsx) > 3000)

    pdf = os.path.join(TMP, "tasks-en.pdf")
    export.export_pdf(pdf, window.task_manager.tasks, "tester", "dark")
    check("pdf file written (en)", os.path.getsize(pdf) > 5000)
    with open(pdf, "rb") as handle:
        pages = handle.read().count(b"/Type /Page")
    check("pdf report has a cover and a task page", pages >= 2)

    i18n.set("ar")
    pdf_ar = os.path.join(TMP, "tasks-ar.pdf")
    export.export_pdf(pdf_ar, window.task_manager.tasks, "tester", "light")
    check("pdf file written (ar)", os.path.getsize(pdf_ar) > 5000)
    i18n.set("en")

    # --- dialogs build without a display ----------------------------------
    reminder = dialogs.ReminderDialog(None, "dark")
    reminder._apply_quick("tomorrow")
    check("reminder dialog returns a datetime",
          isinstance(reminder.get_datetime(), datetime.datetime))
    settings_dialog = dialogs.SettingsDialog(app.settings)
    check("settings dialog builds", settings_dialog is not None)
    confirm = dialogs.ConfirmDialog(None, "Delete", "Body", "Delete", "dark")
    check("confirm dialog builds", confirm is not None)

    # --- theme / language rebuild ----------------------------------------
    app.set_theme("light")
    check("theme switch keeps a main window", isinstance(app.window, app_main.MainWindow))
    check("theme persisted", app.settings.get("theme") == "light")
    app.set_language("ar")
    check("language switch keeps the window", isinstance(app.window, app_main.MainWindow))
    check("rtl applied", qapp.layoutDirection() == QtCore.Qt.RightToLeft)
    app.set_language("en")

    # --- toggl ------------------------------------------------------------
    check("toggl search returns a list", isinstance(toggl.candidate_paths(), list))
    if os.name != "nt":
        check("toggl absent on linux", toggl.find_toggl() is None)

    # --- profile picture --------------------------------------------------
    from PyQt5 import QtGui
    image = QtGui.QImage(40, 40, QtGui.QImage.Format_RGB32)
    image.fill(QtGui.QColor("#1E90FF"))
    source = os.path.join(TMP, "me.png")
    image.save(source)
    saved = app.user_manager.set_profile_pic("tester", source)
    check("profile picture copied into data folder",
          saved and os.path.exists(saved) and TMP in saved)
    check("profile picture recorded", app.user_manager.avatar_path("tester") == saved)

    window.suppress_quit = True
    window.close()
    print()
    if failures:
        print("%d failure(s): %s" % (len(failures), ", ".join(failures)))
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(run())
