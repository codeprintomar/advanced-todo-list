"""The main window: sidebar, task list, composer, reminders and exports."""
import datetime
import os

from PyQt5 import QtCore, QtGui, QtWidgets

from . import config, dialogs, export, icons, quickadd, theme, toggl
from .i18n import category_label, i18n, tr
from .storage import Task, TaskManager
from .sync_page import PhonePage
from .toggl_page import TogglPage
from .widgets import (Avatar, CalendarView, ChipBar, EmptyState, FocusView, IconButton,
                      ProgressRow, SearchField, SectionHeader, StatsView, TaskRow, Toast,
                      set_clock_24h)

VIEWS = ("all", "calendar", "stats", "today", "upcoming", "done", "category")


class _ContextGuard(QtCore.QObject):
    """Swallows right-click menus everywhere except inside a text field."""

    KEEP = (QtWidgets.QLineEdit, QtWidgets.QTextEdit, QtWidgets.QPlainTextEdit)

    def eventFilter(self, watched, event):
        if event.type() == QtCore.QEvent.ContextMenu and not isinstance(watched, self.KEEP):
            return True
        return False


class MainWindow(QtWidgets.QMainWindow):
    reminder_interval_ms = 20 * 1000

    def __init__(self, controller, username, state=None):
        super().__init__()
        self.controller = controller
        self.settings = controller.settings
        self.user_manager = controller.user_manager
        self.username = username
        self.theme_name = self.settings.get("theme")
        self.task_manager = TaskManager(username)
        self.state = dict(state or {})
        self.view = self.state.get("view", "all")
        self.category = self.state.get("category")
        self.search_text = self.state.get("search", "")
        self.cat_filter = self.state.get("cat_filter", "all")
        cal = self.state.get("cal") or {}
        _today = datetime.date.today()
        self.cal_year = int(cal.get("year", _today.year))
        self.cal_month = int(cal.get("month", _today.month))
        try:
            self.cal_selected = datetime.date.fromisoformat(cal.get("selected") or "")
        except (TypeError, ValueError):
            self.cal_selected = _today
        self.pending_due = None
        self._rows = []

        self.setWindowTitle("%s · %s" % (tr("app_name"), username))
        self.setWindowIcon(icons.app_icon())
        width, height = self.state.get("size", (1180, 760))
        # Never open bigger than the screen the user actually has.
        screen = QtWidgets.QApplication.primaryScreen()
        if screen is not None:
            available = screen.availableGeometry()
            width = min(int(width), max(920, available.width() - 40))
            height = min(int(height), max(620, available.height() - 40))
        self.resize(int(width), int(height))
        if self.state.get("pos"):
            x, y = self.state["pos"]
            self.move(int(x), int(y))
        elif screen is not None:
            available = screen.availableGeometry()
            self.move(available.center().x() - self.width() // 2,
                      available.center().y() - self.height() // 2)
        self.setMinimumSize(960, 640)
        self.setLayoutDirection(QtCore.Qt.RightToLeft if i18n.is_rtl else QtCore.Qt.LeftToRight)

        self._build()
        self._refresh()

        self.reminder_timer = QtCore.QTimer(self)
        self.reminder_timer.timeout.connect(self._check_reminders)
        self.reminder_timer.start(self.reminder_interval_ms)
        self._setup_tray()

    # ------------------------------------------------------------------ UI
    def _build(self):
        palette = theme.palette(self.theme_name)
        page = QtWidgets.QWidget()
        page.setObjectName("Page")
        self.setCentralWidget(page)
        layout = QtWidgets.QHBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        layout.addWidget(self._build_sidebar())
        layout.addWidget(self._build_content(), 1)

        self.toast = Toast(page)

    def _build_sidebar(self):
        palette = theme.palette(self.theme_name)
        sidebar = QtWidgets.QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(256)
        box = QtWidgets.QVBoxLayout(sidebar)
        box.setContentsMargins(16, 20, 16, 16)
        box.setSpacing(6)

        brand = QtWidgets.QHBoxLayout()
        brand.setSpacing(10)
        mark = QtWidgets.QLabel()
        mark.setPixmap(icons.logo_pixmap(34))
        brand.addWidget(mark)
        names = QtWidgets.QVBoxLayout()
        names.setSpacing(0)
        name = QtWidgets.QLabel(tr("app_name"))
        name.setObjectName("BrandName")
        sub = QtWidgets.QLabel(config.AUTHOR)
        sub.setObjectName("BrandSub")
        names.addWidget(name)
        names.addWidget(sub)
        brand.addLayout(names, 1)
        box.addLayout(brand)
        box.addSpacing(18)

        self.view_group = QtWidgets.QButtonGroup(self)
        self.view_group.setExclusive(True)
        self._nav_buttons = {}

        for key, icon_name in (("all", "inbox"), ("calendar", "calendar"),
                               ("stats", "target"), ("focus", "timer"),
                               ("toggl", "clock"), ("phone", "globe"),
                               ("today", "sun"),
                               ("upcoming", "clock"), ("done", "check")):
            button = self._nav_button(tr("nav_" + key), icon_name)
            button.clicked.connect(lambda _=False, k=key: self._select_view(k))
            self._nav_buttons[key] = button
            box.addWidget(button)

        box.addSpacing(16)
        categories_label = QtWidgets.QLabel(tr("categories").upper() if not i18n.is_rtl
                                           else tr("categories"))
        categories_label.setObjectName("SectionLabel")
        box.addWidget(categories_label)
        box.addSpacing(4)

        self.category_group = QtWidgets.QButtonGroup(self)
        self.category_group.setExclusive(True)
        self._category_buttons = {}
        category_holder = QtWidgets.QWidget()
        self.category_box = QtWidgets.QVBoxLayout(category_holder)
        self.category_box.setContentsMargins(0, 0, 0, 0)
        self.category_box.setSpacing(2)
        box.addWidget(category_holder)
        for name in self.task_manager.category_names():
            self._add_category_button(self.category_box, name)

        new_category = QtWidgets.QPushButton(tr("new_category"))
        new_category.setObjectName("LinkButton")
        new_category.setCursor(QtCore.Qt.PointingHandCursor)
        new_category.setIcon(icons.icon("plus", palette["blue"], 14))
        new_category.clicked.connect(self._new_category)
        box.addWidget(new_category)

        box.addStretch(1)
        self.progress = ProgressRow(self.theme_name)
        box.addWidget(self.progress)
        box.addSpacing(14)

        divider = QtWidgets.QFrame()
        divider.setObjectName("Divider")
        divider.setFixedHeight(1)
        box.addWidget(divider)
        box.addSpacing(12)

        account = QtWidgets.QHBoxLayout()
        account.setSpacing(10)
        self.avatar = Avatar(34, self.theme_name)
        self.avatar.set_user(self.username, self.user_manager.avatar_path(self.username))
        self.avatar.mousePressEvent = lambda _event: self._open_profile()
        account.addWidget(self.avatar)

        name_box = QtWidgets.QVBoxLayout()
        name_box.setSpacing(0)
        user_label = QtWidgets.QLabel(self.username)
        user_label.setStyleSheet("font-weight: 700; font-size: 9.8pt;")
        sign_out = QtWidgets.QPushButton(tr("sign_out"))
        sign_out.setObjectName("LinkButton")
        sign_out.setCursor(QtCore.Qt.PointingHandCursor)
        sign_out.setStyleSheet(
            "QPushButton { color: %s; font-size: 8.5pt; text-align: left;"
            " background: transparent; padding: 0; }"
            "QPushButton:hover { color: %s; }" % (palette["dim"], palette["red"]))
        sign_out.clicked.connect(self.controller.sign_out)
        name_box.addWidget(user_label)
        name_box.addWidget(sign_out)
        account.addLayout(name_box, 1)

        settings_btn = IconButton("settings", self.theme_name, "mute", 17,
                                  tr("settings"))
        settings_btn.clicked.connect(self._open_settings)
        account.addWidget(settings_btn)
        box.addLayout(account)
        return sidebar

    def _nav_button(self, text, icon_name):
        palette = theme.palette(self.theme_name)
        button = QtWidgets.QPushButton(text)
        button.setObjectName("NavButton")
        button.setCheckable(True)
        button.setCursor(QtCore.Qt.PointingHandCursor)
        button.setIcon(icons.icon(icon_name, palette["mute"], 18))
        button.setIconSize(QtCore.QSize(18, 18))
        button.setMinimumHeight(38)
        self.view_group.addButton(button)
        return button

    def _add_category_button(self, box, name):
        palette = theme.palette(self.theme_name)
        counts = self.task_manager.category_counts()
        label = category_label(name)
        if counts.get(name):
            label = "%s (%d)" % (name, counts[name])
        button = QtWidgets.QPushButton(label)
        button.setObjectName("CategoryButton")
        button.setCheckable(True)
        button.setCursor(QtCore.Qt.PointingHandCursor)
        button.setIcon(icons.icon("folder", palette["mute"], 17))
        button.setIconSize(QtCore.QSize(17, 17))
        button.clicked.connect(lambda _=False, n=name: self._select_category(n))
        self.category_group.addButton(button)
        self._category_buttons[name] = button
        box.addWidget(button)
        return button

    def _build_content(self):
        palette = theme.palette(self.theme_name)
        body = QtWidgets.QWidget()
        body.setObjectName("PageBody")
        box = QtWidgets.QVBoxLayout(body)
        box.setContentsMargins(26, 20, 26, 18)
        box.setSpacing(14)

        header = QtWidgets.QHBoxLayout()
        header.setSpacing(12)
        titles = QtWidgets.QVBoxLayout()
        titles.setSpacing(2)
        self.title_label = QtWidgets.QLabel(tr("nav_all"))
        self.title_label.setObjectName("PageTitle")
        self.sub_label = QtWidgets.QLabel("")
        self.sub_label.setObjectName("PageSub")
        titles.addWidget(self.title_label)
        titles.addWidget(self.sub_label)
        header.addLayout(titles, 1)

        self.search = SearchField(self.theme_name)
        self.search.setPlaceholderText(tr("search_placeholder"))
        self.search.setFixedWidth(230)
        self.search.setText(self.search_text)
        self.search.textChanged.connect(self._on_search)
        header.addWidget(self.search)

        self.export_btn = QtWidgets.QPushButton(tr("export"))
        self.export_btn.setObjectName("GhostButton")
        self.export_btn.setCursor(QtCore.Qt.PointingHandCursor)
        self.export_btn.setIcon(icons.icon("download", palette["mute"], 15))
        self.export_btn.setStyleSheet("padding: 7px 13px; font-size: 9pt;")
        self.export_btn.clicked.connect(self._show_export_menu)
        header.addWidget(self.export_btn)

        self.sort_btn = QtWidgets.QPushButton(tr("sort_by"))
        self.sort_btn.setObjectName("GhostButton")
        self.sort_btn.setCursor(QtCore.Qt.PointingHandCursor)
        self.sort_btn.setIcon(icons.icon("sort", palette["mute"], 15))
        self.sort_btn.setStyleSheet("padding: 7px 13px; font-size: 9pt;")
        self.sort_btn.clicked.connect(self._show_sort_menu)
        header.addWidget(self.sort_btn)

        toggl_btn = IconButton("timer", self.theme_name, "mute", 17, tr("toggl_open"))
        toggl_btn.clicked.connect(self._open_toggl)
        header.addWidget(toggl_btn)

        self.theme_btn = IconButton("sun" if self.theme_name == "dark" else "moon",
                                    self.theme_name, "mute", 17, tr("switch_theme"))
        self.theme_btn.clicked.connect(
            lambda: self.controller.set_theme("light" if self.theme_name == "dark" else "dark"))
        header.addWidget(self.theme_btn)

        self.language_btn = QtWidgets.QPushButton(tr("language_switch"))
        self.language_btn.setCursor(QtCore.Qt.PointingHandCursor)
        self.language_btn.setStyleSheet(
            "QPushButton { color: %s; background: transparent; border: 1px solid %s;"
            " border-radius: 9px; padding: 6px 12px; font-size: 9pt; font-weight: 600; }"
            "QPushButton:hover { color: %s; border-color: %s; }"
            % (palette["mute"], palette["line"], palette["ink"], palette["line2"]))
        self.language_btn.clicked.connect(
            lambda: self.controller.set_language("ar" if i18n.language == "en" else "en"))
        header.addWidget(self.language_btn)
        box.addLayout(header)

        # task list inside a scroll area
        self.scroll = QtWidgets.QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        self.list_host = QtWidgets.QWidget()
        self.list_layout = QtWidgets.QVBoxLayout(self.list_host)
        self.list_layout.setContentsMargins(0, 0, 6, 0)
        self.list_layout.setSpacing(8)
        self.list_layout.addStretch(1)
        self.scroll.setWidget(self.list_host)

        # the month view lives beside the list in a stack, so both keep their place
        self.calendar = CalendarView(
            self.theme_name, first_weekday=int(self.settings.get("first_weekday", 5)))
        self.calendar.day_selected.connect(self._on_calendar_day)
        self.calendar.month_changed.connect(self._on_calendar_month)
        self.calendar.today_requested.connect(self._on_calendar_today)
        self.calendar.add_requested.connect(self._on_calendar_add)
        self.stats_view = StatsView(self.theme_name)
        self.chips = ChipBar(self.task_manager.category_names(), self.cat_filter,
                             self.theme_name)
        self.chips.changed.connect(self._on_cat_filter)
        box.addWidget(self.chips)
        self.stack = QtWidgets.QStackedWidget()
        self.focus_view = FocusView(self.theme_name)
        self.focus_view.session_finished.connect(self._on_focus_finished)
        self.toggl_page = TogglPage(self.theme_name)
        self.phone_page = PhonePage(self.theme_name)
        self.stack.addWidget(self.scroll)
        self.stack.addWidget(self.calendar)
        self.stack.addWidget(self.stats_view)
        self.stack.addWidget(self.focus_view)
        self.stack.addWidget(self.toggl_page)
        self.stack.addWidget(self.phone_page)
        box.addWidget(self.stack, 1)

        # composer
        composer = QtWidgets.QFrame()
        composer.setObjectName("Composer")
        composer_layout = QtWidgets.QHBoxLayout(composer)
        composer_layout.setContentsMargins(14, 8, 10, 8)
        composer_layout.setSpacing(8)

        self.new_task_edit = QtWidgets.QLineEdit()
        self.new_task_edit.setObjectName("ComposerField")
        self.new_task_edit.setPlaceholderText(tr("new_task_placeholder"))
        self.new_task_edit.returnPressed.connect(self._add_task)
        composer_layout.addWidget(self.new_task_edit, 1)

        self.importance_combo = QtWidgets.QComboBox()
        for level in range(4):
            self.importance_combo.addItem(tr("imp_%d" % level), level)
        self.importance_combo.setToolTip(tr("importance"))
        self.importance_combo.setMinimumWidth(120)
        composer_layout.addWidget(self.importance_combo)

        self.category_combo = QtWidgets.QComboBox()
        for name in self.task_manager.category_names():
            self.category_combo.addItem(category_label(name), name)
        self.category_combo.setToolTip(tr("category"))
        self.category_combo.setMinimumWidth(130)
        general_index = self.category_combo.findData("General")
        if general_index >= 0:
            self.category_combo.setCurrentIndex(general_index)
        if self.view == "category" and self.category:
            index = self.category_combo.findData(self.category)
            if index >= 0:
                self.category_combo.setCurrentIndex(index)
        composer_layout.addWidget(self.category_combo)

        self.add_btn = QtWidgets.QPushButton(tr("add"))
        self.add_btn.setObjectName("PrimaryButton")
        self.add_btn.setCursor(QtCore.Qt.PointingHandCursor)
        self.add_btn.setIcon(icons.icon("plus", "#FFFFFF", 16))
        self.add_btn.clicked.connect(self._add_task)
        composer_layout.addWidget(self.add_btn)
        self.composer = composer
        box.addWidget(composer)
        self._install_shortcuts()
        self._make_inert(self)
        return body

    # ------------------------------------------------------- shortcuts, motion
    def _install_shortcuts(self):
        """Keys for the things a person does all day."""
        bindings = (
            ("Ctrl+N", self._focus_new_task),
            ("Ctrl+F", self._focus_search),
            ("Ctrl+1", lambda: self._select_view("all")),
            ("Ctrl+2", lambda: self._select_view("calendar")),
            ("Ctrl+3", lambda: self._select_view("stats")),
            ("Ctrl+4", lambda: self._select_view("focus")),
            ("Ctrl+5", lambda: self._select_view("toggl")),
            ("Ctrl+6", lambda: self._select_view("today")),
            ("Ctrl+7", lambda: self._select_view("upcoming")),
            ("Ctrl+8", lambda: self._select_view("done")),
            ("Ctrl+Shift+F", self._toggle_focus_clock),
            ("F5", self._refresh_now),
            ("Ctrl+E", self._show_export_menu),
            ("Ctrl+,", self._open_settings),
            ("Esc", self._clear_search),
        )
        self._shortcuts = []
        for sequence, handler in bindings:
            shortcut = QtWidgets.QShortcut(QtGui.QKeySequence(sequence), self)
            shortcut.setContext(QtCore.Qt.WindowShortcut)
            shortcut.activated.connect(handler)
            self._shortcuts.append(shortcut)

    def _focus_new_task(self):
        if self.stack.currentIndex() != 0:
            self._select_view("all")
        self.new_task_edit.setFocus()
        self.new_task_edit.selectAll()

    def _focus_search(self):
        if self.stack.currentIndex() != 0:
            self._select_view("all")
        self.search.setFocus()
        self.search.selectAll()

    def _clear_search(self):
        if self.search_text:
            self.search.clear()
            self.search.clearFocus()

    def _toggle_focus_clock(self):
        if self.view != "focus":
            self._select_view("focus")
        if self.focus_view.is_running():
            self.focus_view.stop()
        else:
            self.focus_view.start()

    def _refresh_now(self):
        if self.view == "toggl":
            self.toggl_page.refresh()
        else:
            self._refresh()

    def _make_inert(self, root):
        """Nothing that is not a real control reacts to a click."""
        """Nothing that is not a real control reacts to a click."""
        inputs = (QtWidgets.QLineEdit, QtWidgets.QTextEdit, QtWidgets.QPlainTextEdit,
                  QtWidgets.QSpinBox, QtWidgets.QComboBox, QtWidgets.QDateEdit,
                  QtWidgets.QTimeEdit)
        for widget in root.findChildren(QtWidgets.QWidget):
            if isinstance(widget, inputs):
                continue
            widget.setContextMenuPolicy(QtCore.Qt.NoContextMenu)
        for edit in root.findChildren(QtWidgets.QLineEdit):
            edit.setDragEnabled(False)
        if getattr(self, "_context_guard", None) is None:
            guard = _ContextGuard(self)
            QtWidgets.QApplication.instance().installEventFilter(guard)
            self._context_guard = guard

    def _fade_in(self, widget):
        """A short fade when the page changes, never while typing."""
        effect = QtWidgets.QGraphicsOpacityEffect(widget)
        widget.setGraphicsEffect(effect)
        animation = QtCore.QPropertyAnimation(effect, b"opacity", self)
        animation.setDuration(150)
        animation.setStartValue(0.0)
        animation.setEndValue(1.0)
        animation.setEasingCurve(QtCore.QEasingCurve.OutCubic)
        animation.finished.connect(lambda: self._drop_effect(widget))
        self._fade = animation
        animation.start(QtCore.QAbstractAnimation.DeleteWhenStopped)

    def _drop_effect(self, widget):
        try:
            widget.setGraphicsEffect(None)
        except RuntimeError:
            pass

    # ------------------------------------------------------------- helpers
    def snapshot(self):
        return {
            "view": self.view,
            "category": self.category,
            "search": self.search_text,
            "cat_filter": self.cat_filter,
            "cal": {"year": self.cal_year, "month": self.cal_month,
                    "selected": self.cal_selected.isoformat()},
            "size": (self.width(), self.height()),
            "pos": (self.x(), self.y()),
        }

    def _palette(self):
        return theme.palette(self.theme_name)

    def _visible_tasks(self):
        sort = self.settings.get("sort", "date")
        if self.view == "all":
            buckets = self.task_manager.buckets(
                sort=sort, category=self.cat_filter, query=self.search_text)
            return (buckets["prev"] + buckets["today"] + buckets["future"]
                    + buckets["done_today"])

        tasks = list(self.task_manager.tasks)
        if self.view == "done":
            tasks = [t for t in tasks if t.checked]
        elif self.view == "today":
            today = datetime.date.today()
            tasks = [t for t in tasks
                     if not t.checked
                     and any(dt.date() == today for dt in t.reminder_datetimes())]
        elif self.view == "upcoming":
            today = datetime.date.today()
            tasks = [t for t in tasks
                     if not t.checked
                     and any(dt.date() > today for dt in t.reminder_datetimes())]
        elif self.view == "category" and self.category:
            tasks = [t for t in tasks if t.category == self.category]

        if self.view != "done":
            tasks = [t for t in tasks if not t.checked] + [t for t in tasks if t.checked]
        tasks = [t for t in tasks if t.matches(self.search_text)]
        return self.task_manager.sorted_tasks(tasks, sort)

    def _view_title(self):
        if self.view == "category" and self.category:
            return self.category
        return tr("nav_" + self.view)

    def _empty_state(self):
        if self.search_text:
            return EmptyState("search", tr("empty_search", q=self.search_text),
                              tr("empty_search_hint"), self.theme_name)
        if self.view == "category" and self.category:
            return EmptyState("folder", tr("empty_category", name=self.category),
                              tr("empty_category_hint"), self.theme_name)
        if self.view == "all" and self.cat_filter != "all":
            return EmptyState("folder", tr("empty_category", name=self.cat_filter),
                              tr("empty_category_hint"), self.theme_name)
        mapping = {
            "today": ("calendar", "empty_today", "empty_today_hint"),
            "upcoming": ("clock", "empty_upcoming", "empty_upcoming_hint"),
            "done": ("check", "empty_done", "empty_done_hint"),
            "all": ("sparkle", "empty_all", "empty_all_hint"),
        }
        icon_name, title_key, hint_key = mapping.get(self.view, mapping["all"])
        return EmptyState(icon_name, tr(title_key), tr(hint_key), self.theme_name)

    # ------------------------------------------------------------- home groups
    def _task_row(self, task):
        row = TaskRow(task, self.theme_name)
        row.toggled.connect(self._on_task_toggled)
        row.details_requested.connect(self._on_task_details)
        row.delete_requested.connect(self._on_task_delete)
        row.reminder_requested.connect(self._on_task_reminder)
        row.rename_requested.connect(self._on_task_rename)
        self._rows.append(row)
        return row

    def _render_buckets(self):
        """The home screen: overdue, today, upcoming and what got finished today."""
        palette = self._palette()
        buckets = self.task_manager.buckets(
            sort=self.settings.get("sort", "date"),
            category=self.cat_filter,
            query=self.search_text)
        collapsed = dict(self.settings.get("collapsed") or {})
        open_total = sum(len(buckets[k]) for k in ("prev", "today", "future"))
        done_today = buckets["done_today"]

        if not open_total and not done_today:
            self.list_layout.insertWidget(0, self._empty_state())
            return

        index = 0
        for key, title_key in (("today", "sec_today"), ("prev", "sec_prev"),
                               ("future", "sec_future")):
            items = buckets[key]
            if key != "today" and not items:
                continue
            header = SectionHeader(key, tr(title_key), len(items),
                                   bool(collapsed.get(key)), self.theme_name)
            header.toggled.connect(self._toggle_section)
            self.list_layout.insertWidget(index, header)
            index += 1
            if collapsed.get(key):
                continue
            if not items:
                note = QtWidgets.QLabel(tr("sec_nothing_today"))
                note.setStyleSheet("color: %s; font-size: 9pt; padding: 2px 4px 8px 24px;"
                                   % palette["dim"])
                self.list_layout.insertWidget(index, note)
                index += 1
                continue
            for task in items:
                self.list_layout.insertWidget(index, self._task_row(task))
                index += 1

        if done_today:
            header = SectionHeader("done_today", tr("sec_done_today"), len(done_today),
                                   bool(collapsed.get("done_today")), self.theme_name)
            header.toggled.connect(self._toggle_section)
            self.list_layout.insertWidget(index, header)
            index += 1
            if not collapsed.get("done_today"):
                for task in done_today:
                    self.list_layout.insertWidget(index, self._task_row(task))
                    index += 1

    def _on_focus_finished(self, minutes, title):
        self.task_manager.add_focus(minutes, title)
        self._refresh()
        self._notify(tr("app_name"), tr("focus_saved", n=minutes))

    def _toggle_section(self, key):
        collapsed = dict(self.settings.get("collapsed") or {})
        collapsed[key] = not collapsed.get(key, False)
        self.settings.set("collapsed", collapsed)
        self._refresh()

    def _on_cat_filter(self, name):
        self.cat_filter = name
        self.chips.set_current(name)
        self._refresh()

    def _show_sort_menu(self):
        palette = self._palette()
        menu = QtWidgets.QMenu(self)
        menu.setStyleSheet(
            "QMenu { background: %s; color: %s; border: 1px solid %s; border-radius: 10px;"
            " padding: 6px; }"
            "QMenu::item { padding: 6px 18px; border-radius: 6px; }"
            "QMenu::item:selected { background: %s; color: %s; }"
            % (palette["card"], palette["ink"], palette["line"], palette["blue"], "#FFFFFF"))
        current = self.settings.get("sort", "date")
        for key in ("date", "created", "alpha", "manual"):
            action = menu.addAction(tr("sort_" + key))
            action.setCheckable(True)
            action.setChecked(key == current)
            action.triggered.connect(lambda _=False, value=key: self._set_sort(value))
        menu.exec_(self.sort_btn.mapToGlobal(self.sort_btn.rect().bottomLeft()))

    def _set_sort(self, key):
        self.settings.set("sort", key)
        self._refresh()

    # ------------------------------------------------------------- refresh
    def _refresh(self):
        set_clock_24h(self.settings.get("clock_24h", True))
        self.title_label.setText(self._view_title())
        done, total = self.task_manager.counts()
        visible = self._visible_tasks()
        self.sub_label.setText("%s · %s" % (i18n.plural_tasks(len(visible)),
                                           tr("progress", done=done, total=total)))
        self.progress.set_progress(done, total)

        self.chips.setVisible(self.view in ("all", "today", "upcoming", "done"))
        plain = self.view not in ("calendar", "stats", "focus", "toggl", "phone")
        self.sort_btn.setVisible(plain)
        self.search.setVisible(plain)
        self.export_btn.setVisible(plain)
        self.composer.setVisible(plain)
        for button in self.view_group.buttons():
            button.setChecked(button is self._nav_buttons.get(self.view))
        for name, button in self._category_buttons.items():
            button.setChecked(self.view == "category" and name == self.category)

        if self.view == "calendar":
            self.stack.setCurrentIndex(1)
            self._refresh_calendar()
            return
        if self.view == "toggl":
            self.stack.setCurrentIndex(4)
            self.sub_label.setText(tr("toggl_sub"))
            self.toggl_page.show_cache()
            self.toggl_page.auto_refresh()
            return
        if self.view == "phone":
            self.stack.setCurrentIndex(5)
            self.sub_label.setText(tr("phone_sub"))
            self.phone_page.show_cache()
            return
        if self.view == "focus":
            self.stack.setCurrentIndex(3)
            self.sub_label.setText(tr("focus_total", n=self.task_manager.focus_total()))
            self.focus_view.set_tasks([t.text for t in self.task_manager.tasks
                                       if not t.checked])
            self.focus_view.set_records(self.task_manager.focus_recent(),
                                        self.task_manager.focus_total())
            return
        if self.view == "stats":
            self.stack.setCurrentIndex(2)
            self.stats_view.set_stats(self.task_manager.stats(
                goal=self.settings.get("daily_goal", 5)))
            return
        if self.stack.currentIndex() != 0:
            self.stack.setCurrentIndex(0)
            self._fade_in(self.scroll)

        while self.list_layout.count() > 1:
            item = self.list_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self._rows = []

        if self.view == "all" and not self.search_text:
            self._render_buckets()
            return

        if not visible:
            self.list_layout.insertWidget(0, self._empty_state())
            return

        for index, task in enumerate(visible):
            self.list_layout.insertWidget(index, self._task_row(task))

    # ------------------------------------------------------------ handlers
    def _refresh_calendar(self):
        by_day = {}
        for task in self.task_manager.tasks:
            day = task.due_date()
            if day is not None:
                by_day.setdefault(day, []).append(task)
        dots = {}
        for day, items in by_day.items():
            dots[day] = [theme.category_color(t.category, self.theme_name) for t in items]
        self.calendar.set_state(self.cal_year, self.cal_month, self.cal_selected, dots)

        while self.calendar.day_layout.count() > 1:
            item = self.calendar.day_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        day_tasks = [t for t in by_day.get(self.cal_selected, [])
                     if t.matches(self.search_text)]
        day_tasks.sort(key=lambda t: (t.checked, -t.importance, t.created_at))
        if not day_tasks:
            self.calendar.day_layout.insertWidget(
                0, EmptyState("calendar", tr("cal_none"), tr("cal_none_hint"),
                              self.theme_name))
            return
        for index, task in enumerate(day_tasks):
            row = TaskRow(task, self.theme_name)
            row.toggled.connect(self._on_task_toggled)
            row.details_requested.connect(self._on_task_details)
            row.delete_requested.connect(self._on_task_delete)
            row.reminder_requested.connect(self._on_task_reminder)
            row.rename_requested.connect(self._on_task_rename)
            self.calendar.day_layout.insertWidget(index, row)

    def _on_calendar_day(self, day):
        self.cal_selected = day
        self._refresh()

    def _on_calendar_month(self, year, month):
        self.cal_year, self.cal_month = int(year), int(month)
        self._refresh()

    def _on_calendar_today(self):
        today = datetime.date.today()
        self.cal_year, self.cal_month = today.year, today.month
        self.cal_selected = today
        self._refresh()

    def _on_calendar_add(self, day):
        self.pending_due = day
        self.new_task_edit.setFocus()
        self.toast.show_message(tr("cal_add_day"), self.theme_name)

    def _select_view(self, view):
        self.view = view
        self.category = None
        self._refresh()

    def _select_category(self, name):
        self.view = "category"
        self.category = name
        self._refresh()

    def _on_search(self, text):
        self.search_text = text
        self._refresh()

    def _add_task(self):
        text = self.new_task_edit.text().strip()
        if not text:
            return
        level = int(self.importance_combo.currentData() or 0)
        category = self.category_combo.currentData() or "General"
        names = self.task_manager.category_names()
        aliases = {}
        for name in names:
            aliases[name.lower()] = name
            aliases[category_label(name).lower()] = name
        parsed = quickadd.parse(text, categories=names, aliases=aliases)
        if parsed["category"]:
            category = parsed["category"]
        due = parsed["due"]
        if due is None:
            due = self.pending_due
        if due is None and self.view == "calendar":
            due = self.cal_selected
        task = Task(parsed["title"] or text, checked=False, importance=level,
                    category=category, due=due.isoformat() if due else None,
                    star=parsed["star"], repeat=parsed["repeat"])
        if due is not None and parsed["time"] is not None:
            when = datetime.datetime.combine(due, datetime.time()) + datetime.timedelta(
                minutes=parsed["time"])
            task.reminders = [when.strftime("%Y-%m-%d %H:%M:%S")]
        self.task_manager.add(task)
        self.pending_due = None
        self.new_task_edit.clear()
        self.importance_combo.setCurrentIndex(0)
        self._refresh()
        self.toast.show_message(self._added_message(task), self.theme_name)

    def _added_message(self, task):
        """Say what the quick add understood, so a wrong guess is easy to spot."""
        bits = [tr("task_added")]
        due = task.due_date()
        if due is not None:
            bits.append(due.strftime("%d/%m"))
        next_reminder = task.next_reminder()
        if next_reminder is not None:
            bits.append(next_reminder.strftime("%H:%M"))
        if task.repeat:
            bits.append(tr("repeat_" + task.repeat.get("freq", "day")))
        return "  ·  ".join(bits)

    def _on_task_toggled(self, task_id, checked):
        self.task_manager.set_checked(task_id, checked)
        QtCore.QTimer.singleShot(160, self._refresh)

    def _on_task_details(self, task_id):
        task = self.task_manager.by_id(task_id)
        if not task:
            return
        dialog = dialogs.TaskDetailsDialog(task, self, self.theme_name,
                                           categories=self.task_manager.category_names())
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            self.task_manager.apply_details(task_id, dialog.values())
            self._refresh()
            self.toast.show_message(tr("saved"), self.theme_name)

    def _on_task_delete(self, task_id):
        task = self.task_manager.by_id(task_id)
        if not task:
            return
        if not dialogs.ask(self, tr("delete"), tr("confirm_delete_body", task=task.text),
                           tr("delete"), self.theme_name):
            return
        self.task_manager.remove(task_id)
        self._refresh()
        self.toast.show_message(tr("task_deleted"), self.theme_name)

    def _on_task_rename(self, task_id):
        task = self.task_manager.by_id(task_id)
        if not task:
            return
        text, ok = QtWidgets.QInputDialog.getText(
            self, tr("edit"), tr("task_placeholder"), QtWidgets.QLineEdit.Normal, task.text)
        if ok and text.strip():
            task.text = text.strip()
            self.task_manager.save()
            self._refresh()

    def _on_task_reminder(self, task_id):
        task = self.task_manager.by_id(task_id)
        if not task:
            return
        dialog = dialogs.ReminderDialog(self, self.theme_name)
        if dialog.exec_() != QtWidgets.QDialog.Accepted:
            return
        when = dialog.get_datetime()
        if when <= datetime.datetime.now():
            dialogs.warn(self, tr("reminder_title"), tr("reminder_future"), self.theme_name)
            return
        self.task_manager.add_reminder(task_id, when)
        self._refresh()
        from .widgets import _format_when
        self.toast.show_message(tr("reminder_saved", when=_format_when(when)), self.theme_name)

    def _new_category(self):
        name, ok = QtWidgets.QInputDialog.getText(
            self, tr("new_category"), tr("category_name"))
        if not ok or not name.strip():
            return
        created = self.task_manager.add_category(name.strip())
        if not created:
            return
        self.category_combo.addItem(category_label(created), created)
        self._refresh_categories()
        self._refresh()

    def _refresh_categories(self):
        """Rebuild the sidebar category list in place (counts change often)."""
        while self.category_box.count():
            item = self.category_box.takeAt(0)
            widget = item.widget()
            if widget is not None:
                self.category_group.removeButton(widget)
                widget.deleteLater()
        self._category_buttons = {}
        for name in self.task_manager.category_names():
            self._add_category_button(self.category_box, name)

    def _open_settings(self):
        dialog = dialogs.SettingsDialog(self.settings, self)
        dialog.language_changed.connect(self.controller.set_language)
        dialog.theme_changed.connect(self.controller.set_theme)
        dialog.exec_()
        if dialog.token_saved:
            self._refresh()      # the Toggl page has to know a token arrived

    def _open_profile(self):
        dialog = dialogs.ProfilePicDialog(
            self.username, self.user_manager.avatar_path(self.username),
            self._change_picture, self, self.theme_name)
        dialog.exec_()

    def _change_picture(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, tr("choose_picture"), "", tr("images_filter"))
        if not path:
            return None
        try:
            saved = self.user_manager.set_profile_pic(self.username, path)
        except Exception as error:  # unreadable file, disk full...
            dialogs.warn(self, tr("error"), tr("picture_failed", err=error), self.theme_name)
            return None
        if saved:
            self.avatar.set_user(self.username, saved)
        return saved

    def _show_export_menu(self):
        palette = self._palette()
        menu = QtWidgets.QMenu(self)
        menu.setLayoutDirection(self.layoutDirection())
        excel_action = menu.addAction(icons.icon("sheet", palette["green"], 16),
                                      tr("export_excel"))
        pdf_action = menu.addAction(icons.icon("pdf", palette["red"], 16),
                                    tr("export_pdf"))
        chosen = menu.exec_(QtGui.QCursor.pos())
        if chosen is excel_action:
            self._export("xlsx")
        elif chosen is pdf_action:
            self._export("pdf")

    def _export(self, kind):
        tasks = self._visible_tasks()
        if not tasks:
            self.toast.show_message(tr("export_empty"), self.theme_name)
            return
        default_dir = QtStandardPaths_documents()
        suggested = os.path.join(default_dir, export.default_filename(self.username, kind))
        caption = tr("export_excel") if kind == "xlsx" else tr("export_pdf")
        file_filter = "Excel (*.xlsx)" if kind == "xlsx" else "PDF (*.pdf)"
        path, _ = QtWidgets.QFileDialog.getSaveFileName(self, caption, suggested, file_filter)
        if not path:
            return
        if not path.lower().endswith("." + kind):
            path += "." + kind
        try:
            if kind == "xlsx":
                export.export_excel(path, tasks, self.theme_name)
            else:
                export.export_pdf(path, tasks, self.username, self.theme_name)
        except Exception as error:
            dialogs.warn(self, tr("error"), tr("export_failed", err=error), self.theme_name)
            return
        dialogs.notify(self, caption, tr("export_done", path=path), self.theme_name)

    # ---- reminders -------------------------------------------------------
    def _check_reminders(self):
        now = datetime.datetime.now()
        fired = []
        for task in self.task_manager.tasks:
            for raw in list(task.reminders):
                try:
                    when = datetime.datetime.strptime(raw, "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    task.reminders.remove(raw)
                    continue
                if when <= now:
                    fired.append((task, raw))
        if not fired:
            return
        for task, raw in fired:
            self.task_manager.clear_reminder(task.id, raw)
            self._notify(tr("notification_title"), tr("notification_body", task=task.text))
        self._refresh()

    def _notify(self, title, body):
        if getattr(self, "tray", None) and self.tray.isVisible():
            self.tray.showMessage(title, body, icons.app_icon(), 10000)
            return
        try:
            from plyer import notification
            notification.notify(title=title, message=body,
                                app_name=tr("app_name"), timeout=10)
        except Exception:
            self.toast.show_message("%s · %s" % (title, body), self.theme_name, 5000)

    # ---- toggl -----------------------------------------------------------
    def _open_toggl(self):
        if os.name != "nt":
            dialogs.notify(self, tr("toggl"), tr("toggl_windows_only"), self.theme_name)
            return
        path = toggl.find_toggl(self.settings.get("toggl_path"))
        if not path:
            candidates = toggl.candidate_paths(self.settings.get("toggl_path"))
            text = tr("toggl_missing", paths="\n".join(candidates[:5]))
            if dialogs.ask(self, tr("toggl"), text, tr("toggl_locate"), self.theme_name,
                           danger=False):
                chosen, _ = QtWidgets.QFileDialog.getOpenFileName(
                    self, tr("choose_exe"), "", tr("executables"))
                if chosen:
                    self.settings.set("toggl_path", chosen)
                    self._open_toggl()
            return
        try:
            toggl.launch(path)
        except Exception as error:
            dialogs.warn(self, tr("toggl"), tr("toggl_failed", err=error), self.theme_name)

    # ---- tray / close ----------------------------------------------------
    def _setup_tray(self):
        if not QtWidgets.QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = None
            return
        self.tray = QtWidgets.QSystemTrayIcon(icons.app_icon(), self)
        menu = QtWidgets.QMenu()
        menu.addAction(tr("tray_open"), self.showNormal)
        menu.addAction(tr("tray_quit"), self._quit)
        self.tray.setContextMenu(menu)
        self.tray.setToolTip(tr("app_name"))
        self.tray.activated.connect(self._tray_activated)
        self.tray.show()

    def _tray_activated(self, reason):
        if reason in (QtWidgets.QSystemTrayIcon.Trigger, QtWidgets.QSystemTrayIcon.DoubleClick):
            self.showNormal()
            self.raise_()

    def _quit(self):
        if self.tray:
            self.tray.hide()
        QtWidgets.QApplication.quit()

    def closeEvent(self, event):
        if self.tray:
            self.tray.hide()
        event.accept()
        if not getattr(self, "suppress_quit", False):
            QtWidgets.QApplication.quit()


def QtStandardPaths_documents():
    locations = QtCore.QStandardPaths.standardLocations(QtCore.QStandardPaths.DocumentsLocation)
    return locations[0] if locations else os.path.expanduser("~")
