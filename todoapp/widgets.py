"""Reusable pieces of the interface: task rows, chips, avatar, empty states."""
import datetime

from PyQt5 import QtCore, QtGui, QtWidgets

from . import icons, theme
from .i18n import category_label, i18n, month_name, tr, weekday_names

RADIUS_AVATAR = 0.5

_CLOCK_24H = True


def set_clock_24h(value):
    """Reminders follow the clock the person picked in Settings."""
    global _CLOCK_24H
    _CLOCK_24H = bool(value)


def chip_style(color, background, bold=False, size=8.6):
    return (
        "QFrame#Chip { background: %s; border-radius: 7px; border: none; }"
        "QFrame#Chip QLabel { color: %s; font-size: %spt; font-weight: %s;"
        " background: transparent; }"
        % (background, color, size, "700" if bold else "600")
    )


class Chip(QtWidgets.QFrame):
    """A small rounded label, optionally with a leading icon."""

    def __init__(self, text="", color="#A7B2C8", background="rgba(167,178,200,0.14)",
                 icon_name=None, icon_color=None, bold=False, parent=None):
        super().__init__(parent)
        self.setObjectName("Chip")
        self.setStyleSheet(chip_style(color, background, bold=bold))
        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(9, 3, 9, 3)
        layout.setSpacing(4)
        if icon_name:
            mark = QtWidgets.QLabel()
            mark.setPixmap(icons.pixmap(icon_name, icon_color or color, 11, ratio=2))
            mark.setStyleSheet("background: transparent;")
            layout.addWidget(mark)
        self.label = QtWidgets.QLabel(text)
        self.label.setStyleSheet("background: transparent;")
        layout.addWidget(self.label)
        self.setSizePolicy(QtWidgets.QSizePolicy.Maximum, QtWidgets.QSizePolicy.Fixed)


class IconButton(QtWidgets.QPushButton):
    def __init__(self, name, theme_name="dark", role="mute", size=18, tip="",
                 object_name="IconButton", parent=None):
        super().__init__(parent)
        self.setObjectName(object_name)
        self.setCursor(QtCore.Qt.PointingHandCursor)
        self.setIcon(icons.icon(name, theme.palette(theme_name)[role], size))
        self.setIconSize(QtCore.QSize(size, size))
        self.setFixedSize(size + 14, size + 14)
        if tip:
            self.setToolTip(tip)


class Avatar(QtWidgets.QLabel):
    """Round profile picture, or the user's initials on a brand gradient."""

    def __init__(self, size=36, theme_name="dark", parent=None):
        super().__init__(parent)
        self._size = size
        self._theme = theme_name
        self._initials = ""
        self._path = None
        self.setFixedSize(size, size)
        self.setCursor(QtCore.Qt.PointingHandCursor)

    def set_user(self, username, path=None):
        self._initials = (username or "?")[:2].upper()
        self._path = path
        self._repaint()

    def set_theme(self, theme_name):
        self._theme = theme_name
        self._repaint()

    def _repaint(self):
        size = self._size
        ratio = 2
        pm = QtGui.QPixmap(size * ratio, size * ratio)
        pm.fill(QtCore.Qt.transparent)
        painter = QtGui.QPainter(pm)
        painter.setRenderHint(QtGui.QPainter.Antialiasing, True)
        rect = QtCore.QRectF(0, 0, size * ratio, size * ratio)

        path = QtGui.QPainterPath()
        path.addEllipse(rect)
        painter.setClipPath(path)

        if self._path:
            image = QtGui.QImage(self._path)
            if not image.isNull():
                scaled = image.scaled(
                    int(rect.width()), int(rect.height()),
                    QtCore.Qt.KeepAspectRatioByExpanding,
                    QtCore.Qt.SmoothTransformation,
                )
                source = QtCore.QRect(
                    (scaled.width() - int(rect.width())) // 2,
                    (scaled.height() - int(rect.height())) // 2,
                    int(rect.width()), int(rect.height()),
                )
                painter.drawImage(rect, scaled, source)
                painter.end()
                pm.setDevicePixelRatio(ratio)
                self.setPixmap(pm)
                return

        palette = theme.palette(self._theme)
        gradient = QtGui.QLinearGradient(0, 0, rect.width(), rect.height())
        gradient.setColorAt(0.0, QtGui.QColor(palette["blue"]))
        gradient.setColorAt(1.0, QtGui.QColor(palette["purple2"]))
        painter.fillPath(path, QtGui.QBrush(gradient))
        painter.setPen(QtGui.QColor("#FFFFFF"))
        font = QtGui.QFont(theme.font_family("en"))
        font.setPixelSize(int(size * ratio * 0.42))
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(rect, QtCore.Qt.AlignCenter, self._initials)
        painter.end()
        pm.setDevicePixelRatio(ratio)
        self.setPixmap(pm)


class FocusView(QtWidgets.QWidget):
    """A clock that counts the time spent on one task, and the sessions behind it."""

    session_finished = QtCore.pyqtSignal(int, str)

    def __init__(self, theme_name="dark", parent=None):
        super().__init__(parent)
        self.theme_name = theme_name
        self._seconds = 0
        self._running = False
        self._paused = False
        self._timer = QtCore.QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._tick)
        self._build()

    def _build(self):
        palette = theme.palette(self.theme_name)
        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 6, 0)
        outer.setSpacing(14)

        card = QtWidgets.QFrame()
        card.setObjectName("FocusCard")
        card.setStyleSheet(
            "QFrame#FocusCard { background: %s; border: 1px solid %s; border-radius: 16px; }"
            % (palette["card"], palette["line"]))
        inner = QtWidgets.QVBoxLayout(card)
        inner.setContentsMargins(28, 26, 28, 24)
        inner.setSpacing(14)

        hint = QtWidgets.QLabel(tr("focus_hint"))
        hint.setStyleSheet("color: %s; font-size: 9.5pt;" % palette["mute"])
        hint.setWordWrap(True)
        inner.addWidget(hint)

        self.time_label = QtWidgets.QLabel("00:00")
        self.time_label.setAlignment(QtCore.Qt.AlignCenter)
        self.time_label.setStyleSheet(
            "color: %s; font-size: 46pt; font-weight: 700; letter-spacing: 2px;"
            % palette["ink"])
        inner.addWidget(self.time_label)

        self.task_combo = QtWidgets.QComboBox()
        self.task_combo.setMinimumHeight(36)
        self.task_combo.setStyleSheet(
            "QComboBox { background: %s; color: %s; border: 1px solid %s;"
            " border-radius: 10px; padding: 6px 12px; font-size: 10pt; }"
            % (palette["bg2"], palette["ink"], palette["line"]))
        inner.addWidget(self.task_combo)

        buttons = QtWidgets.QHBoxLayout()
        buttons.setSpacing(10)
        buttons.addStretch(1)
        self.start_btn = QtWidgets.QPushButton(tr("focus_start"))
        self.start_btn.setObjectName("PrimaryButton")
        self.start_btn.setCursor(QtCore.Qt.PointingHandCursor)
        self.start_btn.setMinimumWidth(120)
        self.start_btn.clicked.connect(self.start)
        buttons.addWidget(self.start_btn)

        self.pause_btn = QtWidgets.QPushButton(tr("focus_pause"))
        self.pause_btn.setObjectName("GhostButton")
        self.pause_btn.setCursor(QtCore.Qt.PointingHandCursor)
        self.pause_btn.setMinimumWidth(110)
        self.pause_btn.clicked.connect(self.toggle_pause)
        self.pause_btn.setVisible(False)
        buttons.addWidget(self.pause_btn)

        self.stop_btn = QtWidgets.QPushButton(tr("focus_stop"))
        self.stop_btn.setObjectName("GhostButton")
        self.stop_btn.setCursor(QtCore.Qt.PointingHandCursor)
        self.stop_btn.setMinimumWidth(140)
        self.stop_btn.clicked.connect(self.stop)
        self.stop_btn.setVisible(False)
        buttons.addWidget(self.stop_btn)
        buttons.addStretch(1)
        inner.addLayout(buttons)
        outer.addWidget(card)

        records_card = QtWidgets.QFrame()
        records_card.setObjectName("FocusRecords")
        records_card.setStyleSheet(
            "QFrame#FocusRecords { background: %s; border: 1px solid %s;"
            " border-radius: 16px; }" % (palette["card"], palette["line"]))
        records_box = QtWidgets.QVBoxLayout(records_card)
        records_box.setContentsMargins(22, 18, 22, 18)
        records_box.setSpacing(10)

        head = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel(tr("focus_records"))
        title.setStyleSheet("color: %s; font-size: 9pt; font-weight: 700;"
                            " letter-spacing: 0.6px;" % palette["mute"])
        head.addWidget(title)
        head.addStretch(1)
        self.total_label = QtWidgets.QLabel("")
        self.total_label.setStyleSheet("color: %s; font-size: 9pt;" % palette["dim"])
        head.addWidget(self.total_label)
        records_box.addLayout(head)

        self.records_box = QtWidgets.QVBoxLayout()
        self.records_box.setSpacing(6)
        records_box.addLayout(self.records_box)
        outer.addWidget(records_card)
        outer.addStretch(1)

    # ---- public ----------------------------------------------------------
    def set_tasks(self, titles):
        current = self.task_combo.currentText()
        self.task_combo.clear()
        self.task_combo.addItem(tr("focus_no_task"), "")
        for title in titles:
            self.task_combo.addItem(title, title)
        index = self.task_combo.findData(current) if current else 0
        self.task_combo.setCurrentIndex(max(0, index))

    def set_records(self, records, total):
        palette = theme.palette(self.theme_name)
        while self.records_box.count():
            item = self.records_box.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self.total_label.setText(tr("focus_total", n=total))
        if not records:
            empty = QtWidgets.QLabel(tr("focus_none_yet"))
            empty.setStyleSheet("color: %s; font-size: 9.5pt;" % palette["dim"])
            self.records_box.addWidget(empty)
            return
        for entry in records:
            row = QtWidgets.QWidget()
            line = QtWidgets.QHBoxLayout(row)
            line.setContentsMargins(0, 0, 0, 0)
            line.setSpacing(10)
            name = QtWidgets.QLabel(entry.get("task") or tr("focus_no_task"))
            name.setStyleSheet("color: %s; font-size: 9.5pt;" % palette["ink"])
            line.addWidget(name, 1)
            when = str(entry.get("at", ""))[:10]
            meta = QtWidgets.QLabel("%d %s · %s" % (int(entry.get("min", 0) or 0),
                                                    tr("focus_minutes"), when))
            meta.setStyleSheet("color: %s; font-size: 9pt;" % palette["dim"])
            line.addWidget(meta)
            self.records_box.addWidget(row)

    def is_running(self):
        return self._running

    # ---- the clock -------------------------------------------------------
    def start(self):
        if self._running:
            return
        self._seconds = 0
        self._running = True
        self._paused = False
        self._timer.start()
        self._render_state()

    def toggle_pause(self):
        if not self._running:
            return
        self._paused = not self._paused
        if self._paused:
            self._timer.stop()
        else:
            self._timer.start()
        self._render_state()

    def stop(self):
        if not self._running:
            return
        minutes = int(round(self._seconds / 60.0))
        title = self.task_combo.currentData() or ""
        self._timer.stop()
        self._running = False
        self._paused = False
        self._seconds = 0
        self.time_label.setText("00:00")
        self._render_state()
        if minutes >= 1:
            self.session_finished.emit(minutes, title)

    def _tick(self):
        self._seconds += 1
        self._show_time()

    def _show_time(self):
        hours, rest = divmod(self._seconds, 3600)
        minutes, seconds = divmod(rest, 60)
        if hours:
            self.time_label.setText("%d:%02d:%02d" % (hours, minutes, seconds))
        else:
            self.time_label.setText("%02d:%02d" % (minutes, seconds))

    def _render_state(self):
        self.start_btn.setVisible(not self._running)
        self.pause_btn.setVisible(self._running)
        self.stop_btn.setVisible(self._running)
        self.task_combo.setEnabled(not self._running)
        self.pause_btn.setText(tr("focus_resume") if self._paused else tr("focus_pause"))


class SectionHeader(QtWidgets.QFrame):
    """The fold-away title bar that sits above each group on the home screen."""

    toggled = QtCore.pyqtSignal(str)

    def __init__(self, key, title, count, collapsed=False, theme_name="dark", parent=None):
        super().__init__(parent)
        self.key = key
        self.theme_name = theme_name
        self.collapsed = bool(collapsed)
        palette = theme.palette(theme_name)
        self.setObjectName("SectionHeader")
        self.setCursor(QtCore.Qt.PointingHandCursor)
        self.setStyleSheet(
            "QFrame#SectionHeader { background: transparent; border: none; }"
            "QFrame#SectionHeader:hover QLabel#SectionName { color: %s; }"
            % palette["blue"])
        row = QtWidgets.QHBoxLayout(self)
        row.setContentsMargins(4, 6, 4, 4)
        row.setSpacing(8)

        self.arrow = QtWidgets.QLabel("▸" if self.collapsed else "▾")
        self.arrow.setStyleSheet("color: %s; font-size: 9pt;" % palette["dim"])
        row.addWidget(self.arrow)

        self.name_label = QtWidgets.QLabel(title)
        self.name_label.setObjectName("SectionName")
        self.name_label.setStyleSheet(
            "color: %s; font-size: 9pt; font-weight: 700; letter-spacing: 0.6px;"
            % palette["mute"])
        row.addWidget(self.name_label)

        self.count_label = QtWidgets.QLabel("(%d)" % count)
        self.count_label.setStyleSheet("color: %s; font-size: 9pt;" % palette["dim"])
        row.addWidget(self.count_label)
        row.addStretch(1)

    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            self.toggled.emit(self.key)
        super().mousePressEvent(event)


class ChipBar(QtWidgets.QWidget):
    """The category filter row: All, then one chip per category."""

    changed = QtCore.pyqtSignal(str)

    def __init__(self, names, current="all", theme_name="dark", parent=None):
        super().__init__(parent)
        self.theme_name = theme_name
        self._buttons = {}
        row = QtWidgets.QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        for name in ["all"] + [n for n in names if n != "all"]:
            button = QtWidgets.QPushButton(
                tr("chip_all") if name == "all" else category_label(name))
            button.setCursor(QtCore.Qt.PointingHandCursor)
            button.setCheckable(True)
            button.setChecked(name == current)
            button.clicked.connect(lambda _=False, value=name: self.changed.emit(value))
            row.addWidget(button)
            self._buttons[name] = button
        row.addStretch(1)
        self.set_current(current)

    def set_current(self, current):
        palette = theme.palette(self.theme_name)
        for name, button in self._buttons.items():
            button.setChecked(name == current)
            if name == current:
                button.setStyleSheet(
                    "QPushButton { background: %s; color: #FFFFFF; border: 1px solid %s;"
                    " border-radius: 11px; padding: 4px 12px; font-size: 9pt;"
                    " font-weight: 600; }" % (palette["blue"], palette["blue"]))
            else:
                button.setStyleSheet(
                    "QPushButton { background: transparent; color: %s; border: 1px solid %s;"
                    " border-radius: 11px; padding: 4px 12px; font-size: 9pt; }"
                    "QPushButton:hover { color: %s; border-color: %s; }"
                    % (palette["mute"], palette["line"], palette["ink"], palette["line2"]))


class TaskRow(QtWidgets.QFrame):
    """One task: tick box, title, meta chips and the row's own actions."""

    toggled = QtCore.pyqtSignal(str, bool)
    details_requested = QtCore.pyqtSignal(str)
    delete_requested = QtCore.pyqtSignal(str)
    reminder_requested = QtCore.pyqtSignal(str)
    rename_requested = QtCore.pyqtSignal(str)

    def __init__(self, task, theme_name="dark", parent=None):
        super().__init__(parent)
        self.task = task
        self.theme_name = theme_name
        self.setObjectName("TaskRow")
        self.setCursor(QtCore.Qt.ArrowCursor)
        self._build()

    def _build(self):
        palette = theme.palette(self.theme_name)
        row = QtWidgets.QHBoxLayout(self)
        row.setContentsMargins(14, 11, 12, 11)
        row.setSpacing(12)

        self.check = QtWidgets.QCheckBox()
        self.check.setObjectName("TaskCheck")
        self.check.setChecked(self.task.checked)
        self.check.setCursor(QtCore.Qt.PointingHandCursor)
        self.check.toggled.connect(self._on_toggle)
        row.addWidget(self.check, 0, QtCore.Qt.AlignTop)

        text_box = QtWidgets.QVBoxLayout()
        text_box.setContentsMargins(0, 0, 0, 0)
        text_box.setSpacing(6)

        self.title = QtWidgets.QLabel(self.task.text)
        self.title.setObjectName("TaskTitleDone" if self.task.checked else "TaskTitle")
        self.title.setWordWrap(True)
        self.title.setTextInteractionFlags(QtCore.Qt.NoTextInteraction)
        if self.task.checked:
            font = self.title.font()
            font.setStrikeOut(True)
            self.title.setFont(font)
        text_box.addWidget(self.title)

        chips = QtWidgets.QHBoxLayout()
        chips.setContentsMargins(0, 0, 0, 0)
        chips.setSpacing(6)

        category_chip = Chip(category_label(self.task.category),
                             color=palette["chip_ink"],
                             background=palette["chip_bg"])
        chips.addWidget(category_chip)

        if self.task.importance:
            imp_colors = {
                1: palette["green"],
                2: palette["amber"],
                3: palette["red"],
            }
            color = imp_colors.get(self.task.importance, palette["dim"])
            importance_chip = Chip(
                tr("imp_%d" % self.task.importance),
                color=color,
                background=_alpha(color, 0.16),
                bold=True,
            )
            chips.addWidget(importance_chip)

        if getattr(self.task, "star", False):
            chips.addWidget(Chip("\u2605", color=palette["amber"],
                                 background=_alpha(palette["amber"], 0.16), bold=True))

        done_steps, total_steps = self.task.sub_progress()
        if total_steps:
            chips.addWidget(Chip("%d/%d" % (done_steps, total_steps),
                                 color=palette["mute"],
                                 background=_alpha(palette["mute"], 0.12),
                                 icon_name="layers", icon_color=palette["mute"]))

        next_reminder = self.task.next_reminder()
        if next_reminder:
            chips.addWidget(Chip(_format_when(next_reminder),
                                 color=palette["mute"],
                                 background=_alpha(palette["mute"], 0.12),
                                 icon_name="clock", icon_color=palette["mute"]))

        chips.addStretch(1)
        text_box.addLayout(chips)
        row.addLayout(text_box, 1)

        actions = QtWidgets.QHBoxLayout()
        actions.setContentsMargins(0, 0, 0, 0)
        actions.setSpacing(2)
        self.details_btn = IconButton("layers", self.theme_name, "mute", 16,
                                      tr("det_open"))
        self.rename_btn = IconButton("pencil", self.theme_name, "mute", 16,
                                     tr("edit"))
        self.remind_btn = IconButton("clock", self.theme_name, "mute", 16,
                                     tr("set_reminder"))
        self.delete_btn = IconButton("trash", self.theme_name, "mute", 16,
                                     tr("delete"))
        self.details_btn.clicked.connect(
            lambda: self.details_requested.emit(self.task.id))
        self.rename_btn.clicked.connect(
            lambda: self.rename_requested.emit(self.task.id))
        self.remind_btn.clicked.connect(
            lambda: self.reminder_requested.emit(self.task.id))
        self.delete_btn.clicked.connect(
            lambda: self.delete_requested.emit(self.task.id))
        for button in (self.details_btn, self.rename_btn, self.remind_btn,
                       self.delete_btn):
            actions.addWidget(button, 0, QtCore.Qt.AlignTop)
        row.addLayout(actions, 0)

    def _on_toggle(self, checked):
        self.title.setObjectName("TaskTitleDone" if checked else "TaskTitle")
        font = self.title.font()
        font.setStrikeOut(checked)
        self.title.setFont(font)
        # Re-polish so the object-name style takes effect immediately.
        self.title.style().unpolish(self.title)
        self.title.style().polish(self.title)
        self.toggled.emit(self.task.id, checked)


def _alpha(color, alpha):
    qcolor = QtGui.QColor(color)
    return "rgba(%d, %d, %d, %.2f)" % (qcolor.red(), qcolor.green(), qcolor.blue(), alpha)


def _format_when(when):
    """Reminder text: today shows a time, other days a short localised date."""
    from .i18n import i18n
    locale = QtCore.QLocale("ar" if i18n.is_rtl else "en")
    now = datetime.datetime.now()
    clock = "%H:%M" if _CLOCK_24H else "%-I:%M %p"
    if when.date() == now.date():
        return when.strftime(clock)
    if when.date() == (now + datetime.timedelta(days=1)).date():
        return "%s %s" % (tr("tomorrow_short"), when.strftime(clock))
    stamp = QtCore.QDateTime(when.year, when.month, when.day, when.hour, when.minute)
    pattern = "d MMM HH:mm" if _CLOCK_24H else "d MMM h:mm AP"
    return locale.toString(stamp, pattern)


class EmptyState(QtWidgets.QWidget):
    def __init__(self, icon_name="sparkle", title="", hint="", theme_name="dark",
                 parent=None):
        super().__init__(parent)
        palette = theme.palette(theme_name)
        box = QtWidgets.QVBoxLayout(self)
        box.setContentsMargins(24, 60, 24, 40)
        box.setSpacing(10)
        box.setAlignment(QtCore.Qt.AlignHCenter | QtCore.Qt.AlignTop)

        mark = QtWidgets.QLabel()
        mark.setPixmap(icons.pixmap(icon_name, palette["line2"], 46, ratio=2))
        mark.setAlignment(QtCore.Qt.AlignCenter)
        box.addWidget(mark)

        self.title = QtWidgets.QLabel(title)
        self.title.setObjectName("EmptyTitle")
        self.title.setAlignment(QtCore.Qt.AlignCenter)
        box.addWidget(self.title)

        self.hint = QtWidgets.QLabel(hint)
        self.hint.setObjectName("EmptyHint")
        self.hint.setAlignment(QtCore.Qt.AlignCenter)
        self.hint.setWordWrap(True)
        box.addWidget(self.hint)


class Toast(QtWidgets.QFrame):
    """Short confirmation that fades away by itself."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Toast")
        self.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents, True)
        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(16, 10, 16, 10)
        self.label = QtWidgets.QLabel("")
        layout.addWidget(self.label)
        self.hide()
        self._timer = QtCore.QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)

    def show_message(self, text, theme_name="dark", msecs=2600):
        palette = theme.palette(theme_name)
        self.setStyleSheet(
            "#Toast { background: %s; border: 1px solid %s; border-radius: 12px; }"
            "QLabel { color: %s; font-size: 9.5pt; font-weight: 600; }"
            % (palette["card2"], palette["line2"], palette["ink"])
        )
        self.label.setText(text)
        self.adjustSize()
        if self.parent():
            parent_rect = self.parent().rect()
            self.move((parent_rect.width() - self.width()) // 2,
                      parent_rect.height() - self.height() - 24)
        self.show()
        self.raise_()
        self._timer.start(msecs)


class SearchField(QtWidgets.QLineEdit):
    def __init__(self, theme_name="dark", parent=None):
        super().__init__(parent)
        self.setObjectName("SearchField")
        self.setClearButtonEnabled(True)
        self.set_theme(theme_name)

    def set_theme(self, theme_name):
        palette = theme.palette(theme_name)
        self.addAction(icons.icon("search", palette["dim"], 16),
                       QtWidgets.QLineEdit.LeadingPosition)


class ProgressRow(QtWidgets.QWidget):
    """Thin progress bar plus the done/total caption."""

    def __init__(self, theme_name="dark", parent=None):
        super().__init__(parent)
        self._theme = theme_name
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        self.bar = QtWidgets.QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(6)
        self.bar.setRange(0, 100)
        self.caption = QtWidgets.QLabel("")
        self.caption.setObjectName("Dim")
        layout.addWidget(self.bar)
        layout.addWidget(self.caption)
        self.set_theme(theme_name)

    def set_theme(self, theme_name):
        self._theme = theme_name
        palette = theme.palette(theme_name)
        self.bar.setStyleSheet(
            "QProgressBar { background: %s; border-radius: 3px; }"
            "QProgressBar::chunk { border-radius: 3px; background: qlineargradient("
            "x1:0, y1:0, x2:1, y2:0, stop:0 %s, stop:1 %s); }"
            % (palette["hover"], palette["blue"], palette["purple2"])
        )

    def set_progress(self, done, total):
        percent = int(round(100.0 * done / total)) if total else 0
        self.bar.setValue(percent)
        self.caption.setText(tr("progress", done=done, total=total))

class DayCell(QtWidgets.QFrame):
    """One day in the month grid: the number, plus a dot per task category."""

    clicked = QtCore.pyqtSignal(object)

    def __init__(self, day, theme_name="dark", in_month=True, is_today=False,
                 is_selected=False, dots=None, parent=None):
        super().__init__(parent)
        self.day = day
        self.theme_name = theme_name
        self.in_month = in_month
        self.is_today = is_today
        self.is_selected = is_selected
        self.dots = list(dots or [])
        self.setCursor(QtCore.Qt.PointingHandCursor)
        self.setMinimumHeight(56)
        self.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
        self._build()

    def _build(self):
        palette = theme.palette(self.theme_name)
        self.setObjectName("CalDay")
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(9, 6, 9, 6)
        layout.setSpacing(4)
        self.number = QtWidgets.QLabel(str(self.day.day))
        self.number.setObjectName("CalDayNumber")
        layout.addWidget(self.number, 0, QtCore.Qt.AlignTop)
        dots_row = QtWidgets.QHBoxLayout()
        dots_row.setContentsMargins(0, 0, 0, 0)
        dots_row.setSpacing(3)
        for color in self.dots[:4]:
            dot = QtWidgets.QLabel()
            dot.setFixedSize(6, 6)
            dot.setStyleSheet("background: %s; border-radius: 3px;" % color)
            dots_row.addWidget(dot)
        dots_row.addStretch(1)
        layout.addLayout(dots_row)
        layout.addStretch(1)
        self._apply_style()

    def _apply_style(self):
        palette = theme.palette(self.theme_name)
        if self.is_selected:
            background, border, ink = _alpha(palette["blue"], 0.20), palette["blue"], palette["ink"]
        elif self.is_today:
            background, border, ink = _alpha(palette["blue"], 0.08), palette["line2"], palette["blue"]
        elif not self.in_month:
            background, border, ink = "transparent", "transparent", palette["dim"]
        else:
            background, border, ink = palette["card"], palette["line"], palette["mute"]
        self.setStyleSheet(
            "QFrame#CalDay { background: %s; border: 1px solid %s; border-radius: 10px; }"
            "QFrame#CalDay QLabel#CalDayNumber { color: %s; font-size: 9.6pt;"
            " font-weight: 700; background: transparent; }"
            % (background, border, ink))

    def mousePressEvent(self, event):
        self.clicked.emit(self.day)
        super().mousePressEvent(event)


class CalendarView(QtWidgets.QWidget):
    """A month grid with the chosen day's list beside it."""

    day_selected = QtCore.pyqtSignal(object)
    month_changed = QtCore.pyqtSignal(int, int)
    today_requested = QtCore.pyqtSignal()
    add_requested = QtCore.pyqtSignal(object)

    FIRST_WEEKDAY = 5  # Saturday, the way the week runs in Egypt

    def __init__(self, theme_name="dark", first_weekday=None, parent=None):
        super().__init__(parent)
        self.theme_name = theme_name
        if first_weekday is not None:
            self.FIRST_WEEKDAY = int(first_weekday)
        today = datetime.date.today()
        self.year = today.year
        self.month = today.month
        self.selected = today
        self._dots = {}
        self._cells = []
        self._build()

    # ---------------------------------------------------------------- build
    def _build(self):
        palette = theme.palette(self.theme_name)
        outer = QtWidgets.QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(18)

        left = QtWidgets.QVBoxLayout()
        left.setSpacing(10)

        top = QtWidgets.QHBoxLayout()
        top.setSpacing(6)
        self.month_label = QtWidgets.QLabel("")
        self.month_label.setStyleSheet(
            "font-size: 13pt; font-weight: 700; color: %s; background: transparent;" % palette["ink"])
        top.addWidget(self.month_label)
        top.addStretch(1)
        back_glyph, on_glyph = ("\u203a", "\u2039") if i18n.is_rtl else ("\u2039", "\u203a")
        arrow_style = (
            "QPushButton { color: %s; background: transparent; border: 1px solid %s;"
            " border-radius: 9px; font-size: 13pt; font-weight: 700; padding: 0 0 3px 0; }"
            "QPushButton:hover { color: %s; border-color: %s; }"
            % (palette["mute"], palette["line"], palette["ink"], palette["line2"]))
        prev_btn = QtWidgets.QPushButton(back_glyph)
        prev_btn.setToolTip(tr("cal_prev"))
        prev_btn.setCursor(QtCore.Qt.PointingHandCursor)
        prev_btn.setFixedSize(30, 30)
        prev_btn.setStyleSheet(arrow_style)
        prev_btn.clicked.connect(lambda: self._shift_month(-1))
        top.addWidget(prev_btn)
        next_btn = QtWidgets.QPushButton(on_glyph)
        next_btn.setToolTip(tr("cal_next"))
        next_btn.setCursor(QtCore.Qt.PointingHandCursor)
        next_btn.setFixedSize(30, 30)
        next_btn.setStyleSheet(arrow_style)
        next_btn.clicked.connect(lambda: self._shift_month(1))
        top.addWidget(next_btn)
        today_btn = QtWidgets.QPushButton(tr("cal_today"))
        today_btn.setCursor(QtCore.Qt.PointingHandCursor)
        today_btn.setStyleSheet(
            "QPushButton { color: %s; background: transparent; border: 1px solid %s;"
            " border-radius: 9px; padding: 6px 12px; font-size: 9pt; font-weight: 600; }"
            "QPushButton:hover { color: %s; border-color: %s; }"
            % (palette["mute"], palette["line"], palette["ink"], palette["line2"]))
        today_btn.clicked.connect(self.today_requested.emit)
        top.addWidget(today_btn)
        left.addLayout(top)

        dow = QtWidgets.QHBoxLayout()
        dow.setSpacing(6)
        names = weekday_names()
        for index in range(7):
            label = QtWidgets.QLabel(names[(self.FIRST_WEEKDAY + index + 1) % 7])
            label.setAlignment(QtCore.Qt.AlignCenter)
            label.setStyleSheet("color: %s; font-size: 8.4pt; font-weight: 700;"
                                " background: transparent;" % palette["dim"])
            dow.addWidget(label, 1)
        left.addLayout(dow)

        self.grid = QtWidgets.QGridLayout()
        self.grid.setSpacing(6)
        left.addLayout(self.grid, 1)
        outer.addLayout(left, 3)

        panel = QtWidgets.QVBoxLayout()
        panel.setSpacing(10)
        head = QtWidgets.QHBoxLayout()
        head.setSpacing(8)
        self.day_label = QtWidgets.QLabel("")
        self.day_label.setStyleSheet(
            "font-size: 11pt; font-weight: 700; color: %s; background: transparent;" % palette["ink"])
        head.addWidget(self.day_label)
        head.addStretch(1)
        self.add_btn = QtWidgets.QPushButton(tr("cal_add_day"))
        self.add_btn.setCursor(QtCore.Qt.PointingHandCursor)
        self.add_btn.setStyleSheet(
            "QPushButton { color: %s; background: %s; border: 1px solid %s;"
            " border-radius: 9px; padding: 6px 12px; font-size: 9pt; font-weight: 600; }"
            "QPushButton:hover { border-color: %s; }"
            % (palette["blue"], _alpha(palette["blue"], 0.12), palette["line2"], palette["blue"]))
        self.add_btn.clicked.connect(lambda: self.add_requested.emit(self.selected))
        head.addWidget(self.add_btn)
        panel.addLayout(head)

        self.day_scroll = QtWidgets.QScrollArea()
        self.day_scroll.setWidgetResizable(True)
        self.day_scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.day_scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        self.day_host = QtWidgets.QWidget()
        self.day_layout = QtWidgets.QVBoxLayout(self.day_host)
        self.day_layout.setContentsMargins(0, 0, 6, 0)
        self.day_layout.setSpacing(8)
        self.day_layout.addStretch(1)
        self.day_scroll.setWidget(self.day_host)
        panel.addWidget(self.day_scroll, 1)
        outer.addLayout(panel, 2)

    # --------------------------------------------------------------- render
    def set_state(self, year, month, selected, dots=None):
        self.year, self.month = int(year), int(month)
        self.selected = selected
        if dots is not None:
            self._dots = dots
        self._render_grid()
        self.month_label.setText("%s %d" % (month_name(self.month), self.year))
        self.day_label.setText(self._day_title(self.selected))

    def _day_title(self, day):
        names = weekday_names()
        if day == datetime.date.today():
            return "%s · %s" % (tr("cal_today"), "%d %s" % (day.day, month_name(day.month)))
        return "%s %d %s" % (names[(day.weekday() + 1) % 7], day.day, month_name(day.month))

    def _render_grid(self):
        while self.grid.count():
            item = self.grid.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
        self._cells = []
        first = datetime.date(self.year, self.month, 1)
        offset = (first.weekday() - self.FIRST_WEEKDAY) % 7
        start = first - datetime.timedelta(days=offset)
        today = datetime.date.today()
        for index in range(42):
            day = start + datetime.timedelta(days=index)
            cell = DayCell(day, self.theme_name,
                           in_month=(day.month == self.month),
                           is_today=(day == today),
                           is_selected=(day == self.selected),
                           dots=self._dots.get(day, ()))
            cell.clicked.connect(self._on_day)
            self.grid.addWidget(cell, index // 7, index % 7)
            self._cells.append(cell)

    def _on_day(self, day):
        self.selected = day
        if day.month != self.month or day.year != self.year:
            self.year, self.month = day.year, day.month
            self._render_grid()
            self.month_label.setText("%s %d" % (month_name(self.month), self.year))
        else:
            for cell in self._cells:
                cell.is_selected = (cell.day == day)
                cell._apply_style()
        self.day_label.setText(self._day_title(day))
        self.day_selected.emit(day)

    def _shift_month(self, delta):
        month = self.month + delta
        year = self.year
        if month < 1:
            month, year = 12, year - 1
        elif month > 12:
            month, year = 1, year + 1
        self.month_changed.emit(year, month)

class WeekBars(QtWidgets.QWidget):
    """The last seven days, one bar per day, painted."""

    def __init__(self, theme_name="dark", parent=None):
        super().__init__(parent)
        self.theme_name = theme_name
        self.data = []
        self.setMinimumHeight(150)
        self.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)

    def set_data(self, data):
        self.data = list(data or [])
        self.update()

    def paintEvent(self, _event):
        if not self.data:
            return
        palette = theme.palette(self.theme_name)
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing, True)
        width, height = self.width(), self.height()
        top, bottom = 22, 24
        peak = max([count for _, count in self.data] + [1])
        slot = width / float(len(self.data))
        bar_width = min(40.0, slot * 0.5)
        names = weekday_names()
        font = painter.font()
        font.setPointSizeF(8.0)
        painter.setFont(font)
        for index, (day, count) in enumerate(self.data):
            usable = height - top - bottom
            bar_height = max(usable * (count / float(peak)), 3.0 if count else 2.0)
            x = slot * index + (slot - bar_width) / 2.0
            y = top + usable - bar_height
            painter.setPen(QtCore.Qt.NoPen)
            painter.setBrush(QtGui.QColor(palette["blue"] if count else palette["line"]))
            painter.drawRoundedRect(QtCore.QRectF(x, y, bar_width, bar_height), 6, 6)
            painter.setPen(QtGui.QColor(palette["mute"] if count else palette["dim"]))
            painter.drawText(QtCore.QRectF(x - 10, y - 18, bar_width + 20, 14),
                             QtCore.Qt.AlignCenter, str(count))
            painter.setPen(QtGui.QColor(palette["dim"]))
            label = names[(day.weekday() + 1) % 7]
            painter.drawText(QtCore.QRectF(slot * index, height - bottom + 6, slot, 16),
                             QtCore.Qt.AlignCenter, label)


class Heatmap(QtWidgets.QWidget):
    """Twelve weeks of finished work, one small square per day."""

    COLUMNS = 12

    def __init__(self, theme_name="dark", parent=None):
        super().__init__(parent)
        self.theme_name = theme_name
        self.data = []
        self.setMinimumHeight(96)
        self.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)

    def set_data(self, data):
        self.data = list(data or [])
        self.update()

    def paintEvent(self, _event):
        if not self.data:
            return
        palette = theme.palette(self.theme_name)
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing, True)
        rows = 7
        columns = max(1, (len(self.data) + rows - 1) // rows)
        gap = 4
        cell = min((self.width() - gap * (columns - 1)) / float(columns),
                   (self.height() - gap * (rows - 1)) / float(rows))
        peak = max([count for _, count in self.data] + [1])
        base = QtGui.QColor(palette["blue"])
        for index, (_day, count) in enumerate(self.data):
            column, row = index // rows, index % rows
            x = column * (cell + gap)
            y = row * (cell + gap)
            if count:
                colour = QtGui.QColor(base)
                colour.setAlphaF(0.30 + 0.70 * min(1.0, count / float(peak)))
            else:
                colour = QtGui.QColor(palette["line"])
            painter.setPen(QtCore.Qt.NoPen)
            painter.setBrush(colour)
            painter.drawRoundedRect(QtCore.QRectF(x, y, cell, cell), 3, 3)


class StatsView(QtWidgets.QWidget):
    """The progress page: today against the goal, the streak, the week, the run."""

    def __init__(self, theme_name="dark", parent=None):
        super().__init__(parent)
        self.theme_name = theme_name
        self._values = {}
        self._build()

    def _card(self, key, caption):
        palette = theme.palette(self.theme_name)
        card = QtWidgets.QFrame()
        card.setObjectName("Card")
        box = QtWidgets.QVBoxLayout(card)
        box.setContentsMargins(16, 14, 16, 14)
        box.setSpacing(4)
        value = QtWidgets.QLabel("0")
        value.setStyleSheet("font-size: 22pt; font-weight: 700; color: %s;"
                            " background: transparent;" % palette["ink"])
        label = QtWidgets.QLabel(caption)
        label.setStyleSheet("font-size: 9pt; color: %s; background: transparent;"
                            % palette["dim"])
        box.addWidget(value)
        box.addWidget(label)
        self._values[key] = value
        return card

    def _section(self, title):
        palette = theme.palette(self.theme_name)
        label = QtWidgets.QLabel(title)
        label.setStyleSheet("font-size: 9pt; font-weight: 700; letter-spacing: 0.6px;"
                            " color: %s; background: transparent;" % palette["dim"])
        return label

    def _build(self):
        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(16)

        cards = QtWidgets.QHBoxLayout()
        cards.setSpacing(12)
        cards.addWidget(self._card("done_today", tr("stats_done_today")), 1)
        cards.addWidget(self._card("streak", tr("stats_streak")), 1)
        cards.addWidget(self._card("total_done", tr("stats_total_done")), 1)
        cards.addWidget(self._card("total_open", tr("stats_open")), 1)
        outer.addLayout(cards)

        outer.addWidget(self._section(tr("stats_week")))
        self.week = WeekBars(self.theme_name)
        outer.addWidget(self.week, 1)

        outer.addWidget(self._section(tr("stats_heat")))
        self.heat = Heatmap(self.theme_name)
        outer.addWidget(self.heat)

    def set_stats(self, stats):
        self._values["done_today"].setText("%d / %d" % (stats["done_today"], stats["goal"]))
        self._values["streak"].setText(str(stats["streak"]))
        self._values["total_done"].setText(str(stats["total_done"]))
        self._values["total_open"].setText(str(stats["total_open"]))
        self.week.set_data(stats["week"])
        self.heat.set_data(stats["heat"])

