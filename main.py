"""Entry point: wires the app together and handles the screenshot self-test.

Run normally:      AdvancedTodoList.exe
Screenshot proof:  AdvancedTodoList.exe --selftest <folder>
"""
import argparse
import datetime
import os
import sys

from PyQt5 import QtCore, QtGui, QtWidgets

from todoapp import config, session, theme
from todoapp.i18n import i18n, tr
from todoapp.dialogs import SettingsDialog, TaskDetailsDialog
from todoapp.storage import Task
from todoapp.login import LoginWindow
from todoapp.main_window import MainWindow
from todoapp.storage import Settings, Task, TaskManager, UserManager


class App:
    """Owns the settings, the accounts and whichever window is open."""

    def __init__(self, qapp):
        self.qapp = qapp
        self.settings = Settings()
        self.user_manager = UserManager()
        self.window = None
        self._rebuilding = False
        i18n.set(self.settings.get("language"))
        self.apply_style()

    # ---- styling ---------------------------------------------------------
    def apply_style(self):
        language = self.settings.get("language")
        i18n.set(language)
        direction = QtCore.Qt.RightToLeft if i18n.is_rtl else QtCore.Qt.LeftToRight
        self.qapp.setLayoutDirection(direction)
        QtCore.QLocale.setDefault(QtCore.QLocale("ar" if i18n.is_rtl else "en"))
        theme.apply_theme(self.qapp, self.settings.get("theme"), language)

    def set_language(self, code):
        if code == self.settings.get("language"):
            return
        self.settings.set("language", code)
        self.rebuild_window()

    def set_theme(self, name):
        if name == self.settings.get("theme"):
            return
        self.settings.set("theme", name)
        self.rebuild_window()

    # ---- windows ---------------------------------------------------------
    def show_login(self):
        self._swap(LoginWindow(self))

    def signed_in(self, username, created=False):
        window = MainWindow(self, username)
        self._swap(window)
        # he asked to type the password once, not every time he opens the app
        session.remember(username, self.user_manager.password_hash(username))
        if created:
            window.toast.show_message(tr("account_created"), window.theme_name)

    def sign_out(self):
        session.forget()
        self.show_login()

    def rebuild_window(self, state=None):
        """Language and theme changes rebuild the window in place."""
        self.apply_style()
        current = self.window
        if isinstance(current, MainWindow):
            snapshot = state or current.snapshot()
            self._swap(MainWindow(self, current.username, snapshot))
        elif isinstance(current, LoginWindow):
            self._swap(LoginWindow(self))

    def _swap(self, new_window):
        old = self.window
        self.window = new_window
        new_window.show()
        if old is not None and old is not new_window:
            if isinstance(old, MainWindow):
                old.suppress_quit = True
            old.close()
            old.deleteLater()


def _silence_missing_console():
    """A windowed build has no stdout/stderr; give print() somewhere to go."""
    for name in ("stdout", "stderr"):
        if getattr(sys, name) is None:
            setattr(sys, name, open(os.devnull, "w", encoding="utf-8"))


def _enable_windows_taskbar_identity():
    if os.name != "nt":
        return
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "%s.%s" % (config.AUTHOR, config.APP_ID))
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Screenshot self-test (used by the Windows build to prove the EXE renders)
# ---------------------------------------------------------------------------
SAMPLE_TASKS = [
    ("Ship the GradeOS update", 3, "Work", ["#release"]),
    ("Review physics notes before tomorrow's lesson", 2, "Study", []),
    ("Call the print shop about the flyers", 2, "Work", []),
    ("Back up the CodePrint site files", 1, "Work", []),
    ("Plan next week's video script", 2, "Channel", ["#script"]),
    ("Renew the domain", 1, "Work", []),
    ("Read 20 pages", 0, "Personal", []),
    ("Fix the login screen colours", 3, "Work", ["#ui"]),
]
SAMPLE_TASKS_AR = [
    ("تسليم تحديث GradeOS", 3, "شغل", ["#تسليم"]),
    ("مراجعة مذكرة الفيزياء قبل درس بكرة", 2, "دراسة", []),
    ("الاتصال بمكتبة الطباعة بخصوص الفلايرز", 2, "شغل", []),
    ("أخذ نسخة احتياطية من ملفات موقع CodePrint", 1, "شغل", []),
    ("كتابة سكريبت فيديو الأسبوع الجاي", 2, "القناة", ["#سكريبت"]),
    ("تجديد الدومين", 1, "شغل", []),
    ("قراءة 20 صفحة", 0, "شخصي", []),
    ("ظبط ألوان شاشة الدخول", 3, "شغل", ["#تصميم"]),
]


PHONE_DEMO_EN = {
    "rev": 1,
    "cats": [{"id": "work", "name": "Work", "color": "#5C8DFF", "order": 0},
             {"id": "study", "name": "Study", "color": "#34D399", "order": 1},
             {"id": "home", "name": "Personal", "color": "#F2B84B", "order": 2}],
    "tasks": [
        ("p1", "Send the flyer quote to the print shop", "work", 1, False, True, 0, 2, 1),
        ("p2", "Physics revision before tomorrow's lesson", "study", 1, False, False, 1, 3, 1),
        ("p3", "Renew the domain", "work", 3, False, False, 2, 0, 0),
        ("p4", "Record the video intro", "work", 4, False, False, 3, 2, 0),
        ("p5", "Read 20 pages", "study", 2, False, False, 4, 0, 0),
        ("p6", "Pay the internet bill", "home", -1, True, False, 5, 0, 0),
        ("p7", "Back up the CodePrint site files", "work", -2, True, False, 6, 0, 0),
    ],
}
PHONE_DEMO_AR = {
    "rev": 1,
    "cats": [{"id": "work", "name": "شغل", "color": "#5C8DFF", "order": 0},
             {"id": "study", "name": "دراسة", "color": "#34D399", "order": 1},
             {"id": "home", "name": "شخصي", "color": "#F2B84B", "order": 2}],
    "tasks": [
        ("p1", "إرسال عرض سعر الفلايرز لمكتبة الطباعة", "work", 1, False, True, 0, 2, 1),
        ("p2", "مراجعة الفيزياء قبل درس بكرة", "study", 1, False, False, 1, 3, 1),
        ("p3", "تجديد الدومين", "work", 3, False, False, 2, 0, 0),
        ("p4", "تسجيل مقدمة الفيديو", "work", 4, False, False, 3, 2, 0),
        ("p5", "قراءة 20 صفحة", "study", 2, False, False, 4, 0, 0),
        ("p6", "دفع فاتورة الإنترنت", "home", -1, True, False, 5, 0, 0),
        ("p7", "نسخة احتياطية من ملفات موقع CodePrint", "work", -2, True, False, 6, 0, 0),
    ],
}


def _phone_demo(arabic=False, now=None):
    """A phone document for the proof shots: the shape the worker returns."""
    now = now or datetime.datetime.now()
    source = PHONE_DEMO_AR if arabic else PHONE_DEMO_EN
    tasks = []
    for task_id, title, cat, offset, done, star, order, pri, steps in source["tasks"]:
        due = (now.date() + datetime.timedelta(days=offset)).isoformat()
        subs = [{"id": "%s-s%d" % (task_id, index), "title": "step %d" % (index + 1),
                 "done": index < steps} for index in range(3 if steps else 0)]
        tasks.append({"id": task_id, "title": title, "notes": "", "cat": cat,
                      "due": due, "done": done, "star": star, "pri": pri,
                      "subs": subs, "updated": int(now.timestamp() * 1000),
                      "order": order})
    return {"rev": source["rev"], "updatedAt": int(now.timestamp() * 1000),
            "cats": source["cats"], "deleted": [], "tasks": tasks,
            "settings": {"tgReminders": True}}


def _seed_demo(username="omar", password="demo1234", arabic=False, reset=False):
    manager = UserManager()
    if not manager.exists(username):
        manager.register(username, password)
    tasks = TaskManager(username)
    if reset:
        tasks.tasks = []
    if not tasks.tasks:
        now = datetime.datetime.now()
        source = SAMPLE_TASKS_AR if arabic else SAMPLE_TASKS
        for index, (text, importance, category, _tags) in enumerate(source):
            task = Task(text, checked=index in (3, 6), importance=importance,
                        category=category)
            if task.checked:   # so the home screen has a "done today" group to show
                task.completed_at = now.isoformat(timespec="seconds")
            if index == 1:
                task.reminders = [(now + datetime.timedelta(hours=3)).strftime("%Y-%m-%d %H:%M:%S")]
            if index == 4:
                task.reminders = [(now + datetime.timedelta(days=2)).strftime("%Y-%m-%d %H:%M:%S")]
            # spread the sample work across the month so the calendar has something to show
            task.due = (now.date() + datetime.timedelta(days=(index * 2) - 4)).isoformat()
            tasks.tasks.append(task)
        # a couple of finished focus sessions, so the focus page has a history to show
        tasks.focus = [
            {"at": (now - datetime.timedelta(days=1, hours=2)).isoformat(timespec="seconds"),
             "min": 45, "task": source[0][0]},
            {"at": (now - datetime.timedelta(hours=3)).isoformat(timespec="seconds"),
             "min": 25, "task": source[2][0]},
        ]
        tasks.save()
    return username, password


def run_selftest(out_dir, username="omar", password="demo1234"):
    """Render the real windows and save PNGs. Returns the list of files."""
    from PyQt5 import QtTest

    os.makedirs(out_dir, exist_ok=True)
    saved = []

    def capture(widget, filename):
        widget.show()
        widget.raise_()
        widget.activateWindow()
        QtTest.QTest.qWait(500)
        QtWidgets.QApplication.processEvents()
        pixmap = widget.grab()
        path = os.path.join(out_dir, filename)
        pixmap.save(path, "PNG")
        saved.append(path)
        widget.hide()
        return path

    # 1) sign-in screen, English / midnight
    app = App(QtWidgets.QApplication.instance())
    app.settings.set("language", "en")
    app.settings.set("theme", "dark")
    app.apply_style()
    login = LoginWindow(app)
    login.username_edit.setText(username)
    login.password_edit.setText(password)
    capture(login, "01-login-en-dark.png")

    # 2) main window, English / midnight
    _seed_demo(username, password, arabic=False, reset=True)
    main_window = MainWindow(app, username)
    main_window.resize(1180, 760)   # the proof shows the design size, not the clamp
    capture(main_window, "02-main-en-dark.png")

    # 2b) the same window on the calendar, English / midnight
    main_window._select_view("calendar")
    main_window.resize(1180, 760)
    capture(main_window, "05-calendar-en-dark.png")
    main_window.suppress_quit = True
    main_window.close()

    # 2c) one task with its detail fields open
    detail_task = next((t for t in main_window.task_manager.tasks if not t.checked), None)
    if detail_task is not None:
        detail_task.notes = "Bring the two colour samples and the quote from last week."
        detail_task.star = True
        detail_task.subs = [
            {"id": "s1", "title": "Check the paper weight", "done": True},
            {"id": "s2", "title": "Confirm the delivery date", "done": False},
            {"id": "s3", "title": "Ask about the bulk price", "done": False},
        ]
        detail_task.repeat = {"freq": "week", "interval": 1}
        detail_task.reminders = [
            (datetime.datetime.now() + datetime.timedelta(days=2)).replace(
                hour=9, minute=0, second=0).strftime("%Y-%m-%d %H:%M:%S")]
        detail_task.due = (datetime.date.today() + datetime.timedelta(days=2)).isoformat()
        details_dialog = TaskDetailsDialog(
            detail_task, main_window, main_window.theme_name,
            categories=main_window.task_manager.category_names())
        details_dialog.resize(560, 720)
        capture(details_dialog, "07-details-en-dark.png")
        details_dialog.close()

    # 2c2) the settings, where the week start, the daily goal and the clock live
    settings_dialog = SettingsDialog(app.settings, main_window)
    settings_dialog.resize(520, 560)
    capture(settings_dialog, "10-settings-en-dark.png")
    settings_dialog.close()

    # 2d) the progress page, with a few weeks of finished work behind it
    import random
    random.seed(7)
    for back in range(70):
        for _ in range(random.choice((0, 0, 0, 1, 1, 2))):
            done_at = datetime.datetime.now() - datetime.timedelta(
                days=back, hours=random.randint(1, 6))
            main_window.task_manager.tasks.append(Task(
                "Finished sample work", checked=True, category="Work",
                created_at=(done_at - datetime.timedelta(days=1)).isoformat(timespec="seconds"),
                completed_at=done_at.isoformat(timespec="seconds")))
    for hours in (2, 5, 7):
        done_at = datetime.datetime.now() - datetime.timedelta(hours=hours)
        main_window.task_manager.tasks.append(Task(
            "Finished sample work", checked=True, category="Study",
            created_at=done_at.isoformat(timespec="seconds"),
            completed_at=done_at.isoformat(timespec="seconds")))
    main_window._select_view("stats")
    main_window.resize(1180, 760)
    capture(main_window, "08-progress-en-dark.png")
    main_window._select_view("all")

    # 2e) the focus clock, ticking for real while the shot is taken
    main_window._select_view("focus")
    main_window.resize(1180, 760)
    main_window.focus_view.task_combo.setCurrentIndex(
        min(1, main_window.focus_view.task_combo.count() - 1))
    main_window.focus_view.start()
    main_window.focus_view._seconds = 1525   # a session well under way, so the shot shows the clock at work
    main_window.focus_view._show_time()
    capture(main_window, "11-focus-en-dark.png")
    main_window.focus_view.stop()
    main_window._select_view("all")

    # 2f) the Toggl page, reading a demo cache (no token, no account, no network)
    from todoapp import toggl_api
    demo_now = datetime.datetime.now()
    demo_entries = []
    for back, minutes, task in ((0, 95, "Client site build"), (0, 40, "Invoices and admin"),
                                (1, 130, "Client site build"), (2, 60, "Physics revision"),
                                (3, 45, "Physics revision"), (4, 115, "Client site build"),
                                (6, 80, "Invoices and admin")):
        start = (demo_now - datetime.timedelta(days=back)).replace(hour=9, minute=0, second=0)
        demo_entries.append({"description": task,
                             "start": start.isoformat(),
                             "stop": (start + datetime.timedelta(minutes=minutes)).isoformat(),
                             "duration": minutes * 60})
    toggl_api.write_cache({"fetched_at": demo_now.isoformat(timespec="seconds"),
                           "entries": demo_entries,
                           "range": [(demo_now.date() - datetime.timedelta(days=29)).isoformat(),
                                     demo_now.date().isoformat()],
                           "blocked_until": "", "wait_minutes": 15})
    main_window.toast.hide()
    main_window._select_view("toggl")
    main_window.resize(1180, 980)
    capture(main_window, "12-toggl-en-dark.png")
    toggl_api.write_cache({"fetched_at": "", "entries": [], "range": ["", ""],
                           "blocked_until": "", "wait_minutes": 15})
    main_window._select_view("all")

    # 2h) the phone list, reading a demo copy (no key, no account, no network)
    from todoapp import sync_api, sync_key
    sync_key.save_key("demo-key-for-the-shot")
    sync_api.write_cache(_phone_demo(now=demo_now), now=demo_now)
    main_window.toast.hide()
    main_window._select_view("phone")
    main_window.resize(1180, 980)
    capture(main_window, "13-phone-en-dark.png")
    main_window._select_view("all")

    # 2g) the printed report, from the very tasks on screen
    from todoapp import export as export_module
    report_en = os.path.join(out_dir, "20-report-en.pdf")
    export_module.export_pdf(report_en, main_window.task_manager.tasks, username)
    saved.append(report_en)

    # 3) main window, Arabic / daylight (right-to-left, same features)
    app.settings.set("language", "ar")
    app.settings.set("theme", "light")
    app.apply_style()
    arabic_user = "ليلى"
    _seed_demo(arabic_user, password, arabic=True, reset=True)
    arabic_window = MainWindow(app, arabic_user)
    arabic_window.resize(1180, 760)
    capture(arabic_window, "03-main-ar-light.png")

    # 4) calendar, Arabic / daylight
    arabic_window._select_view("calendar")
    arabic_window.resize(1180, 760)
    capture(arabic_window, "06-calendar-ar-light.png")

    # 4b) the phone list, Arabic / daylight
    sync_api.write_cache(_phone_demo(arabic=True, now=demo_now), now=demo_now)
    arabic_window._select_view("phone")
    arabic_window.resize(1180, 900)
    capture(arabic_window, "14-phone-ar-light.png")
    arabic_window._select_view("all")
    sync_key.clear_key()
    sync_api.clear_cache()
    arabic_window.suppress_quit = True
    arabic_window.close()

    # 5) the same report in Arabic, right to left
    report_ar = os.path.join(out_dir, "21-report-ar.pdf")
    export_module.export_pdf(report_ar, arabic_window.task_manager.tasks, arabic_user)
    saved.append(report_ar)

    print("screenshots written:")
    for path in saved:
        print("  " + path)
    return saved


def build_qapplication(argv):
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling, True)
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixmaps, True)
    app = QtWidgets.QApplication(argv)
    app.setApplicationName(config.APP_NAME)
    app.setApplicationDisplayName(config.APP_NAME)
    app.setOrganizationName(config.AUTHOR)
    app.setApplicationVersion(config.VERSION)
    theme.load_fonts()
    return app


def main(argv=None):
    argv = list(sys.argv if argv is None else argv)
    parser = argparse.ArgumentParser(description=config.APP_NAME, add_help=True)
    parser.add_argument("--selftest", metavar="DIR", default=None,
                        help="render the main screens to PNG and exit")
    parser.add_argument("--demo", action="store_true",
                        help="open the main window with sample data (build check)")
    parser.add_argument("--lang", choices=("en", "ar"), default=None)
    parser.add_argument("--theme", choices=("dark", "light"), default=None)
    parser.add_argument("--version", action="store_true")
    args, qt_args = parser.parse_known_args(argv[1:])

    if args.version:
        print("%s %s" % (config.APP_NAME, config.VERSION))
        return 0

    _silence_missing_console()
    _enable_windows_taskbar_identity()
    if args.selftest:
        os.environ.setdefault("ATODO_DATA_DIR",
                              os.path.join(os.environ.get("TEMP", "/tmp"),
                                           "atodo-selftest"))
    config.migrate_legacy_data()

    qapp = build_qapplication([argv[0]] + qt_args)

    if args.lang or args.theme:
        settings = Settings()
        if args.lang:
            settings.set("language", args.lang)
        if args.theme:
            settings.set("theme", args.theme)

    if args.selftest:
        run_selftest(args.selftest)
        return 0

    if args.demo:
        os.environ.setdefault(
            "ATODO_DATA_DIR",
            os.path.join(os.environ.get("TEMP", "/tmp"), "atodo-demo"))
        username, _password = _seed_demo()
        app = App(qapp)
        window = MainWindow(app, username)
        app.window = window
        window.show()
        return qapp.exec_()

    app = App(qapp)
    remembered = session.restore(app.user_manager)
    if remembered:
        app.signed_in(remembered)
    else:
        app.show_login()
    return qapp.exec_()


if __name__ == "__main__":
    sys.exit(main())
