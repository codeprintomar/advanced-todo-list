"""Small windows: reminder picker, profile picture, settings, confirmations."""
import datetime
import os
import subprocess

from PyQt5 import QtCore, QtGui, QtWidgets

from . import config, icons, theme, toggl
from .i18n import i18n, tr
from .widgets import Avatar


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

    # ---- handlers --------------------------------------------------------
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
