"""Small windows: reminder picker, profile picture, settings, confirmations."""
import datetime
import os
import subprocess

from PyQt5 import QtCore, QtGui, QtWidgets

from . import config, icons, theme, toggl, toggl_api
from .i18n import category_label, i18n, tr, weekday_names
from .widgets import Avatar, IconButton


class BaseDialog(QtWidgets.QDialog):
    def __init__(self, parent=None, theme_name="dark", width=380):
        super().__init__(parent)
        self.theme_name = theme_name
        self.setWindowFlag(QtCore.Qt.WindowContextHelpButtonHint, False)
        self.setMinimumWidth(width)
        self.setModal(True)
        self.setLayoutDirection(QtCore.Qt.RightToLeft if i18n.is_rtl else QtCore.Qt.LeftToRight)

    def header(self, layout, title, subtitle=None, icon_name=None):
        row = QtWidgets.QHBoxLayout()
        row.setSpacing(12)
        if icon_name:
            mark = QtWidgets.QLabel()
            mark.setPixmap(icons.pixmap(icon_name, theme.palette(self.theme_name)["blue"], 22))
            row.addWidget(mark, 0, QtCore.Qt.AlignTop)
        text = QtWidgets.QVBoxLayout()
        text.setSpacing(2)
        label = QtWidgets.QLabel(title)
        label.setObjectName("LoginTitle")
        text.addWidget(label)
        if subtitle:
            sub = QtWidgets.QLabel(subtitle)
            sub.setObjectName("LoginSub")
            sub.setWordWrap(True)
            text.addWidget(sub)
        row.addLayout(text, 1)
        layout.addLayout(row)


class ReminderDialog(BaseDialog):
    """Date, time and three shortcuts for the times people actually pick."""

    def __init__(self, parent=None, theme_name="dark"):
        super().__init__(parent, theme_name, 400)
        self.setWindowTitle(tr("reminder_title"))

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(14)
        self.header(layout, tr("reminder_title"), icon_name="clock")

        fields = QtWidgets.QHBoxLayout()
        fields.setSpacing(10)

        date_box = QtWidgets.QVBoxLayout()
        date_box.setSpacing(6)
        date_label = QtWidgets.QLabel(tr("reminder_date"))
        date_label.setObjectName("FieldLabel")
        self.date_edit = QtWidgets.QDateEdit(QtCore.QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("dd MMM yyyy")
        date_box.addWidget(date_label)
        date_box.addWidget(self.date_edit)
        fields.addLayout(date_box, 3)

        time_box = QtWidgets.QVBoxLayout()
        time_box.setSpacing(6)
        time_label = QtWidgets.QLabel(tr("reminder_time"))
        time_label.setObjectName("FieldLabel")
        self.time_edit = QtWidgets.QTimeEdit(QtCore.QTime.currentTime())
        self.time_edit.setDisplayFormat("HH:mm")
        time_box.addWidget(time_label)
        time_box.addWidget(self.time_edit)
        fields.addLayout(time_box, 2)
        layout.addLayout(fields)

        quick = QtWidgets.QHBoxLayout()
        quick.setSpacing(8)
        for label, delta in (
            ("+1h", datetime.timedelta(hours=1)),
            ("20:00", None),
            ("09:00", "tomorrow"),
        ):
            button = QtWidgets.QPushButton(label)
            button.setObjectName("GhostButton")
            button.setCursor(QtCore.Qt.PointingHandCursor)
            button.setStyleSheet("padding: 6px 12px; font-size: 9pt;")
            button.clicked.connect(lambda _=False, d=delta: self._apply_quick(d))
            quick.addWidget(button)
        quick.addStretch(1)
        layout.addLayout(quick)

        buttons = QtWidgets.QHBoxLayout()
        buttons.setSpacing(10)
        buttons.addStretch(1)
        cancel = QtWidgets.QPushButton(tr("cancel"))
        cancel.clicked.connect(self.reject)
        ok = QtWidgets.QPushButton(tr("save"))
        ok.setDefault(True)
        ok.clicked.connect(self.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(ok)
        layout.addLayout(buttons)

    def _apply_quick(self, delta):
        now = datetime.datetime.now()
        if isinstance(delta, datetime.timedelta):
            target = now + delta
        elif delta == "tomorrow":
            target = (now + datetime.timedelta(days=1)).replace(
                hour=9, minute=0, second=0, microsecond=0)
        else:
            hour, minute = 20, 0
            target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if target <= now:
                target += datetime.timedelta(days=1)
        self.date_edit.setDate(QtCore.QDate(target.year, target.month, target.day))
        self.time_edit.setTime(QtCore.QTime(target.hour, target.minute))

    def get_datetime(self):
        date = self.date_edit.date()
        time = self.time_edit.time()
        return datetime.datetime(date.year(), date.month(), date.day(),
                                 time.hour(), time.minute())


class ProfilePicDialog(BaseDialog):
    """The picture at full size, with the way to change it."""

    def __init__(self, username, picture_path, on_change, parent=None, theme_name="dark"):
        super().__init__(parent, theme_name, 420)
        self.setWindowTitle(tr("profile_picture"))
        self.on_change = on_change
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(16)

        self.avatar = Avatar(300, theme_name)
        self.avatar.set_user(username, picture_path)
        self.avatar.setCursor(QtCore.Qt.ArrowCursor)
        self.avatar.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(self.avatar, 0, QtCore.Qt.AlignHCenter)

        self.hint = QtWidgets.QLabel("" if picture_path else tr("no_picture"))
        self.hint.setObjectName("Dim")
        self.hint.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(self.hint)

        buttons = QtWidgets.QHBoxLayout()
        buttons.setSpacing(10)
        change = QtWidgets.QPushButton(tr("change_picture"))
        change.setObjectName("PrimaryButton")
        change.setCursor(QtCore.Qt.PointingHandCursor)
        change.clicked.connect(self._change)
        close = QtWidgets.QPushButton(tr("close"))
        close.clicked.connect(self.accept)
        buttons.addWidget(change)
        buttons.addWidget(close)
        layout.addLayout(buttons)

    def _change(self):
        new_path = self.on_change()
        if new_path:
            self.avatar.set_user(self.avatar._initials, new_path)
            self.hint.setText("")


class SettingsDialog(BaseDialog):
    """Language, theme, the Toggl path and where the data lives."""

    language_changed = QtCore.pyqtSignal(str)
    theme_changed = QtCore.pyqtSignal(str)

    def __init__(self, settings, parent=None):
        theme_name = settings.get("theme")
        super().__init__(parent, theme_name, 460)
        self.settings = settings
        self.token_saved = False     # so the window behind knows to reload
        self.setWindowTitle(tr("settings"))
        self._build()

    def _build(self):
        theme_name = self.settings.get("theme")
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(16)
        self.header(layout, tr("settings"), icon_name="settings")

        # appearance -------------------------------------------------------
        appearance = QtWidgets.QGroupBox(tr("settings_appearance"))
        appearance.setStyleSheet(
            "QGroupBox { border: 1px solid %s; border-radius: 12px; margin-top: 12px;"
            " padding: 14px 14px 10px 14px; color: %s; font-weight: 600; }"
            "QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 4px; }"
            % (theme.palette(theme_name)["line"], theme.palette(theme_name)["mute"])
        )
        form = QtWidgets.QFormLayout(appearance)
        form.setSpacing(10)
        form.setLabelAlignment(QtCore.Qt.AlignLeading)

        self.language_combo = QtWidgets.QComboBox()
        for code in ("en", "ar"):
            self.language_combo.addItem("English" if code == "en" else "العربية", code)
        self.language_combo.setCurrentIndex(0 if self.settings.get("language") == "en" else 1)
        self.language_combo.currentIndexChanged.connect(self._language_picked)
        form.addRow(tr("settings_language"), self.language_combo)

        self.theme_combo = QtWidgets.QComboBox()
        self.theme_combo.addItem(tr("theme_dark"), "dark")
        self.theme_combo.addItem(tr("theme_light"), "light")
        self.theme_combo.setCurrentIndex(0 if theme_name == "dark" else 1)
        self.theme_combo.currentIndexChanged.connect(self._theme_picked)
        form.addRow(tr("settings_theme"), self.theme_combo)

        self.week_combo = QtWidgets.QComboBox()
        names = weekday_names()
        for offset in range(7):
            weekday = (5 + offset) % 7  # Saturday first, then the rest of the week
            self.week_combo.addItem(names[(weekday + 1) % 7], weekday)
        current_week = int(self.settings.get("first_weekday", 5))
        found = self.week_combo.findData(current_week)
        self.week_combo.setCurrentIndex(found if found >= 0 else 0)
        self.week_combo.currentIndexChanged.connect(self._week_picked)
        form.addRow(tr("settings_first_day"), self.week_combo)

        self.goal_spin = QtWidgets.QSpinBox()
        self.goal_spin.setRange(1, 30)
        self.goal_spin.setValue(int(self.settings.get("daily_goal", 5)))
        self.goal_spin.valueChanged.connect(
            lambda value: self.settings.set("daily_goal", int(value)))
        form.addRow(tr("settings_daily_goal"), self.goal_spin)

        self.clock_check = QtWidgets.QCheckBox(tr("settings_clock24"))
        self.clock_check.setObjectName("StepCheck")
        self.clock_check.setChecked(bool(self.settings.get("clock_24h", True)))
        self.clock_check.toggled.connect(
            lambda value: self.settings.set("clock_24h", bool(value)))
        form.addRow("", self.clock_check)
        layout.addWidget(appearance)

        # integrations -----------------------------------------------------
        integrations = QtWidgets.QGroupBox(tr("settings_integrations"))
        integrations.setStyleSheet(appearance.styleSheet())
        box = QtWidgets.QVBoxLayout(integrations)
        box.setSpacing(8)
        self.toggl_status = QtWidgets.QLabel()
        self.toggl_status.setWordWrap(True)
        self.toggl_status.setObjectName("Dim")
        box.addWidget(self.toggl_status)
        row = QtWidgets.QHBoxLayout()
        row.setSpacing(8)
        locate = QtWidgets.QPushButton(tr("toggl_locate"))
        locate.setObjectName("GhostButton")
        locate.setCursor(QtCore.Qt.PointingHandCursor)
        locate.setStyleSheet("padding: 8px 14px; font-size: 9pt;")
        locate.clicked.connect(self._locate_toggl)
        row.addWidget(locate)
        row.addStretch(1)
        box.addLayout(row)

        # the token lives in its own file; this field never shows it back
        divider = QtWidgets.QFrame()
        divider.setFixedHeight(1)
        divider.setStyleSheet("background: %s;" % theme.palette(theme_name)["line"])
        box.addWidget(divider)
        token_label = QtWidgets.QLabel(tr("toggl_token_label"))
        token_label.setStyleSheet("font-size: 9pt; font-weight: 600;")
        box.addWidget(token_label)
        token_hint = QtWidgets.QLabel(tr("toggl_token_hint"))
        token_hint.setObjectName("Dim")
        token_hint.setWordWrap(True)
        box.addWidget(token_hint)

        token_row = QtWidgets.QHBoxLayout()
        token_row.setSpacing(8)
        self.token_edit = QtWidgets.QLineEdit()
        self.token_edit.setEchoMode(QtWidgets.QLineEdit.Password)
        self.token_edit.setPlaceholderText("••••••••")
        self.token_edit.setMinimumHeight(32)
        token_row.addWidget(self.token_edit, 1)
        save_token = QtWidgets.QPushButton(tr("toggl_save"))
        save_token.setObjectName("GhostButton")
        save_token.setCursor(QtCore.Qt.PointingHandCursor)
        save_token.setStyleSheet("padding: 8px 14px; font-size: 9pt;")
        save_token.clicked.connect(self._save_token)
        token_row.addWidget(save_token)
        self.remove_token = QtWidgets.QPushButton(tr("toggl_remove"))
        self.remove_token.setObjectName("LinkButton")
        self.remove_token.setCursor(QtCore.Qt.PointingHandCursor)
        self.remove_token.clicked.connect(self._remove_token)
        token_row.addWidget(self.remove_token)
        box.addLayout(token_row)

        self.token_status = QtWidgets.QLabel("")
        self.token_status.setObjectName("Dim")
        self.token_status.setWordWrap(True)
        box.addWidget(self.token_status)
        layout.addWidget(integrations)

        # data -------------------------------------------------------------
        data_box = QtWidgets.QGroupBox(tr("settings_data"))
        data_box.setStyleSheet(appearance.styleSheet())
        data_layout = QtWidgets.QVBoxLayout(data_box)
        data_layout.setSpacing(8)
        hint = QtWidgets.QLabel(tr("settings_data_hint"))
        hint.setObjectName("Dim")
        hint.setWordWrap(True)
        data_layout.addWidget(hint)
        path_label = QtWidgets.QLabel(config.data_dir())
        path_label.setWordWrap(True)
        path_label.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)
        path_label.setStyleSheet("font-size: 9pt;")
        data_layout.addWidget(path_label)
        open_button = QtWidgets.QPushButton(tr("open_folder"))
        open_button.setObjectName("GhostButton")
        open_button.setCursor(QtCore.Qt.PointingHandCursor)
        open_button.setStyleSheet("padding: 8px 14px; font-size: 9pt;")
        open_button.clicked.connect(self._open_data_folder)
        data_layout.addWidget(open_button, 0, QtCore.Qt.AlignLeading)
        layout.addWidget(data_box)

        about = QtWidgets.QLabel(tr("about_line", app=tr("app_name"),
                                    version=config.VERSION, author=config.AUTHOR))
        about.setObjectName("Dim")
        layout.addWidget(about)

        buttons = QtWidgets.QHBoxLayout()
        buttons.addStretch(1)
        close = QtWidgets.QPushButton(tr("close"))
        close.clicked.connect(self.accept)
        buttons.addWidget(close)
        layout.addLayout(buttons)

        self._refresh_toggl()
        self._refresh_token()

    # ---- handlers --------------------------------------------------------
    def accept(self):
        # A token typed and then closed without pressing Save still counts:
        # he should not have to guess that the button is the only way in.
        if self.token_edit.text().strip():
            self._save_token()
        super().accept()

    def closeEvent(self, event):
        if self.token_edit.text().strip():
            self._save_token()
        super().closeEvent(event)

    def _week_picked(self, _index):
        self.settings.set("first_weekday", int(self.week_combo.currentData()))

    def _language_picked(self, _index):
        code = self.language_combo.currentData()
        self.settings.set("language", code)
        self.language_changed.emit(code)

    def _theme_picked(self, _index):
        name = self.theme_combo.currentData()
        self.settings.set("theme", name)
        self.theme_changed.emit(name)

    def _refresh_toggl(self):
        path = toggl.find_toggl(self.settings.get("toggl_path"))
        if path:
            self.toggl_status.setText(path)
            self.toggl_status.setStyleSheet(
                "color: %s; font-size: 9pt;" % theme.palette(self.settings.get("theme"))["green"])
        else:
            self.toggl_status.setText(tr("not_found"))
            self.toggl_status.setStyleSheet(
                "color: %s; font-size: 9pt;" % theme.palette(self.settings.get("theme"))["amber"])

    def _refresh_token(self):
        saved = toggl_api.has_token()
        self.token_status.setText(tr("toggl_token_saved") if saved else tr("toggl_no_token"))
        self.remove_token.setVisible(saved)
        self.token_edit.setPlaceholderText("••••••••" if saved else "")

    def _save_token(self):
        token = self.token_edit.text().strip()
        if not token:
            return
        toggl_api.save_token(token)
        self.token_edit.clear()      # nothing on screen can carry it away
        self._refresh_token()
        self.token_status.setText(tr("toggl_token_ok"))
        self.token_saved = True

    def _remove_token(self):
        toggl_api.clear_token()
        toggl_api.write_cache({"fetched_at": "", "entries": [], "blocked_until": "",
                               "wait_minutes": toggl_api.FIRST_WAIT_MINUTES})
        self.token_saved = True
        self._refresh_token()

    def _locate_toggl(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, tr("choose_exe"), "", tr("executables"))
        if path:
            self.settings.set("toggl_path", path)
            self._refresh_toggl()

    def _open_data_folder(self):
        folder = config.data_dir()
        if os.name == "nt":
            os.startfile(folder)  # noqa: S606 - opening our own folder
        else:
            subprocess.Popen(["xdg-open", folder])


class TaskDetailsDialog(BaseDialog):
    """Everything about one task: notes, steps, repeat and reminders."""

    def __init__(self, task, parent=None, theme_name="dark", categories=None):
        super().__init__(parent, theme_name, 540)
        self.task = task
        self.theme_name = theme_name
        self.categories = list(categories or [task.category])
        self._sub_rows = []
        self._reminders = list(task.reminders or [])
        self.setWindowTitle(tr("det_title"))

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 18)
        layout.setSpacing(12)
        self.header(layout, tr("det_title"), tr("det_sub"), icon_name="layers")

        self.title_edit = QtWidgets.QLineEdit(task.text)
        self.title_edit.setPlaceholderText(tr("new_task_placeholder"))
        layout.addWidget(self.title_edit)

        self.notes_edit = QtWidgets.QPlainTextEdit(task.notes or "")
        self.notes_edit.setPlaceholderText(tr("det_notes_ph"))
        self.notes_edit.setFixedHeight(84)
        layout.addWidget(self.notes_edit)

        fields = QtWidgets.QHBoxLayout()
        fields.setSpacing(10)
        self.category_combo = QtWidgets.QComboBox()
        for name in self.categories:
            self.category_combo.addItem(category_label(name), name)
        index = self.category_combo.findData(task.category)
        if index >= 0:
            self.category_combo.setCurrentIndex(index)
        fields.addWidget(self.category_combo, 1)

        self.importance_combo = QtWidgets.QComboBox()
        for level in range(4):
            self.importance_combo.addItem(tr("imp_%d" % level), level)
        self.importance_combo.setCurrentIndex(max(0, min(3, int(task.importance or 0))))
        fields.addWidget(self.importance_combo, 1)
        layout.addLayout(fields)

        row2 = QtWidgets.QHBoxLayout()
        row2.setSpacing(10)
        due_label = QtWidgets.QLabel(tr("det_due"))
        due_label.setObjectName("FieldLabel")
        row2.addWidget(due_label)
        self.due_edit = QtWidgets.QDateEdit()
        self.due_edit.setCalendarPopup(True)
        self.due_edit.setDisplayFormat("dd/MM/yyyy")
        self.due_edit.setMinimumDate(QtCore.QDate(2000, 1, 1))
        self.due_edit.setSpecialValueText(tr("det_no_due"))
        due = task.due_date()
        if due is not None:
            self.due_edit.setDate(QtCore.QDate(due.year, due.month, due.day))
        else:
            self.due_edit.setDate(QtCore.QDate(2000, 1, 1))
        row2.addWidget(self.due_edit, 1)
        self.star_check = QtWidgets.QCheckBox(tr("det_star"))
        self.star_check.setObjectName("StepCheck")
        self.star_check.setChecked(bool(task.star))
        row2.addWidget(self.star_check, 1)
        layout.addLayout(row2)

        row3 = QtWidgets.QHBoxLayout()
        row3.setSpacing(10)
        repeat_label = QtWidgets.QLabel(tr("det_repeat"))
        repeat_label.setObjectName("FieldLabel")
        row3.addWidget(repeat_label)
        self.repeat_combo = QtWidgets.QComboBox()
        for key, label in ((None, tr("det_never")), ("day", tr("det_daily")),
                           ("week", tr("det_weekly")), ("month", tr("det_monthly")),
                           ("year", tr("det_yearly"))):
            self.repeat_combo.addItem(label, key)
        current = (task.repeat or {}).get("freq")
        found = self.repeat_combo.findData(current)
        self.repeat_combo.setCurrentIndex(found if found >= 0 else 0)
        row3.addWidget(self.repeat_combo, 2)
        row3.addWidget(QtWidgets.QLabel(tr("det_every")))
        self.repeat_every = QtWidgets.QSpinBox()
        self.repeat_every.setRange(1, 30)
        self.repeat_every.setValue(int((task.repeat or {}).get("interval") or 1))
        row3.addWidget(self.repeat_every, 1)
        layout.addLayout(row3)

        steps_label = QtWidgets.QLabel(tr("det_steps"))
        steps_label.setObjectName("FieldLabel")
        layout.addWidget(steps_label)
        self.steps_box = QtWidgets.QVBoxLayout()
        self.steps_box.setSpacing(6)
        layout.addLayout(self.steps_box)
        for step in (task.subs or []):
            self._add_step_row(step.get("title", ""), step.get("done", False))
        add_step = QtWidgets.QPushButton(tr("det_add_step"))
        add_step.setObjectName("GhostButton")
        add_step.setCursor(QtCore.Qt.PointingHandCursor)
        add_step.clicked.connect(self._add_step)
        step_row = QtWidgets.QHBoxLayout()
        step_row.addWidget(add_step)
        step_row.addStretch(1)
        layout.addLayout(step_row)

        rem_label = QtWidgets.QLabel(tr("det_reminders"))
        rem_label.setObjectName("FieldLabel")
        layout.addWidget(rem_label)
        self.rem_box = QtWidgets.QVBoxLayout()
        self.rem_box.setSpacing(4)
        layout.addLayout(self.rem_box)
        add_rem = QtWidgets.QPushButton(tr("det_add_reminder"))
        add_rem.setObjectName("GhostButton")
        add_rem.setCursor(QtCore.Qt.PointingHandCursor)
        add_rem.clicked.connect(self._add_reminder)
        rem_row = QtWidgets.QHBoxLayout()
        rem_row.addWidget(add_rem)
        rem_row.addStretch(1)
        layout.addLayout(rem_row)

        layout.addStretch(1)

        footer = QtWidgets.QHBoxLayout()
        footer.setSpacing(8)
        cancel = QtWidgets.QPushButton(tr("cancel"))
        cancel.setObjectName("GhostButton")
        cancel.setCursor(QtCore.Qt.PointingHandCursor)
        cancel.clicked.connect(self.reject)
        save = QtWidgets.QPushButton(tr("save"))
        save.setObjectName("PrimaryButton")
        save.setCursor(QtCore.Qt.PointingHandCursor)
        save.clicked.connect(self.accept)
        footer.addStretch(1)
        footer.addWidget(cancel)
        footer.addWidget(save)
        layout.addLayout(footer)

        self._refresh_reminders()

    # ---- small pieces ----------------------------------------------------
    def _remove_button(self):
        palette = theme.palette(self.theme_name)
        button = QtWidgets.QPushButton("\u00d7")
        button.setCursor(QtCore.Qt.PointingHandCursor)
        button.setFixedSize(24, 24)
        button.setToolTip(tr("delete"))
        button.setStyleSheet(
            "QPushButton { color: %s; background: transparent; border: 1px solid %s;"
            " border-radius: 8px; font-size: 11pt; padding: 0 0 2px 0; }"
            "QPushButton:hover { color: %s; border-color: %s; }"
            % (palette["mute"], palette["line"], palette["red"], palette["red"]))
        return button

    @staticmethod
    def _reminder_text(raw):
        try:
            when = datetime.datetime.strptime(raw, "%Y-%m-%d %H:%M:%S")
        except (TypeError, ValueError):
            return str(raw)
        return when.strftime("%d/%m  %H:%M")

    # ---- steps -----------------------------------------------------------
    def _add_step(self):
        entry = self._add_step_row("", False)
        entry["edit"].setFocus()

    def _add_step_row(self, title="", done=False):
        holder = QtWidgets.QWidget()
        line = QtWidgets.QHBoxLayout(holder)
        line.setContentsMargins(0, 0, 0, 0)
        line.setSpacing(8)
        check = QtWidgets.QCheckBox()
        check.setObjectName("StepCheck")
        check.setChecked(bool(done))
        edit = QtWidgets.QLineEdit(title)
        edit.setPlaceholderText(tr("det_step_ph"))
        remove = self._remove_button()
        line.addWidget(check)
        line.addWidget(edit, 1)
        line.addWidget(remove)
        self.steps_box.addWidget(holder)
        entry = {"holder": holder, "check": check, "edit": edit}
        self._sub_rows.append(entry)
        remove.clicked.connect(lambda: self._remove_step(entry))
        return entry

    def _remove_step(self, entry):
        if entry in self._sub_rows:
            self._sub_rows.remove(entry)
        entry["holder"].setParent(None)

    # ---- reminders -------------------------------------------------------
    def _add_reminder(self):
        dialog = ReminderDialog(self, self.theme_name)
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            when = dialog.get_datetime()
            if when is not None:
                self._reminders.append(when.strftime("%Y-%m-%d %H:%M:%S"))
                self._reminders.sort()
                self._refresh_reminders()

    def _drop_reminder(self, raw):
        if raw in self._reminders:
            self._reminders.remove(raw)
        self._refresh_reminders()

    def _refresh_reminders(self):
        while self.rem_box.count():
            item = self.rem_box.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
        if not self._reminders:
            label = QtWidgets.QLabel(tr("det_none_yet"))
            label.setObjectName("Muted")
            self.rem_box.addWidget(label)
            return
        for raw in list(self._reminders):
            holder = QtWidgets.QWidget()
            line = QtWidgets.QHBoxLayout(holder)
            line.setContentsMargins(0, 0, 0, 0)
            line.setSpacing(8)
            text = QtWidgets.QLabel(self._reminder_text(raw))
            text.setObjectName("Muted")
            remove = self._remove_button()
            remove.clicked.connect(lambda _=False, r=raw: self._drop_reminder(r))
            line.addWidget(text, 1)
            line.addWidget(remove)
            self.rem_box.addWidget(holder)

    # ---- result ----------------------------------------------------------
    def values(self):
        steps = []
        for entry in self._sub_rows:
            title = entry["edit"].text().strip()
            if title:
                steps.append({"id": "", "title": title, "done": entry["check"].isChecked()})
        due = self.due_edit.date()
        has_due = due != self.due_edit.minimumDate()
        frequency = self.repeat_combo.currentData()
        return {
            "text": self.title_edit.text().strip() or self.task.text,
            "notes": self.notes_edit.toPlainText().strip(),
            "category": self.category_combo.currentData() or self.task.category,
            "importance": int(self.importance_combo.currentData() or 0),
            "star": self.star_check.isChecked(),
            "due": ("%04d-%02d-%02d" % (due.year(), due.month(), due.day())
                    if has_due else None),
            "subs": steps,
            "repeat": ({"freq": frequency, "interval": int(self.repeat_every.value())}
                       if frequency else None),
            "reminders": sorted(self._reminders),
        }


class ConfirmDialog(BaseDialog):
    def __init__(self, parent, title, body, confirm_text, theme_name="dark", danger=True):
        super().__init__(parent, theme_name, 400)
        self.setWindowTitle(title)
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)

        heading = QtWidgets.QLabel(title)
        heading.setObjectName("LoginTitle")
        layout.addWidget(heading)

        text = QtWidgets.QLabel(body)
        text.setObjectName("Muted")
        text.setWordWrap(True)
        layout.addWidget(text)

        buttons = QtWidgets.QHBoxLayout()
        buttons.setSpacing(10)
        buttons.addStretch(1)
        cancel = QtWidgets.QPushButton(tr("cancel"))
        cancel.clicked.connect(self.reject)
        buttons.addWidget(cancel)
        confirm = QtWidgets.QPushButton(confirm_text)
        confirm.setCursor(QtCore.Qt.PointingHandCursor)
        if danger:
            confirm.setStyleSheet(
                "background: %s; color: #FFFFFF; font-weight: 700;"
                " padding: 9px 16px; border-radius: 10px; border: none;"
                % theme.palette(theme_name)["red"])
        else:
            confirm.setObjectName("PrimaryButton")
        confirm.setDefault(True)
        confirm.clicked.connect(self.accept)
        buttons.addWidget(confirm)
        layout.addLayout(buttons)


def ask(parent, title, body, confirm_text, theme_name="dark", danger=True):
    dialog = ConfirmDialog(parent, title, body, confirm_text, theme_name, danger)
    return dialog.exec_() == QtWidgets.QDialog.Accepted


def notify(parent, title, body, theme_name="dark"):
    box = QtWidgets.QMessageBox(parent)
    box.setWindowTitle(title)
    box.setText(body)
    box.setIcon(QtWidgets.QMessageBox.Information)
    box.setStandardButtons(QtWidgets.QMessageBox.Ok)
    box.button(QtWidgets.QMessageBox.Ok).setText(tr("ok"))
    box.exec_()


def warn(parent, title, body, theme_name="dark"):
    box = QtWidgets.QMessageBox(parent)
    box.setWindowTitle(title)
    box.setText(body)
    box.setIcon(QtWidgets.QMessageBox.Warning)
    box.setStandardButtons(QtWidgets.QMessageBox.Ok)
    box.button(QtWidgets.QMessageBox.Ok).setText(tr("ok"))
    box.exec_()
