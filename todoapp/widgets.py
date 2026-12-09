"""Reusable pieces of the interface: task rows, chips, avatar, empty states."""
import datetime

from PyQt5 import QtCore, QtGui, QtWidgets

from . import icons, theme
from .i18n import category_label, tr

RADIUS_AVATAR = 0.5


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


class TaskRow(QtWidgets.QFrame):
    """One task: tick box, title, meta chips and the row's own actions."""

    toggled = QtCore.pyqtSignal(str, bool)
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
        self.rename_btn = IconButton("pencil", self.theme_name, "mute", 16,
                                     tr("edit"))
        self.remind_btn = IconButton("clock", self.theme_name, "mute", 16,
                                     tr("set_reminder"))
        self.delete_btn = IconButton("trash", self.theme_name, "mute", 16,
                                     tr("delete"))
        self.rename_btn.clicked.connect(
            lambda: self.rename_requested.emit(self.task.id))
        self.remind_btn.clicked.connect(
            lambda: self.reminder_requested.emit(self.task.id))
        self.delete_btn.clicked.connect(
            lambda: self.delete_requested.emit(self.task.id))
        for button in (self.rename_btn, self.remind_btn, self.delete_btn):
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
    if when.date() == now.date():
        return when.strftime("%H:%M")
    if when.date() == (now + datetime.timedelta(days=1)).date():
        return "%s %s" % (tr("tomorrow_short"), when.strftime("%H:%M"))
    stamp = QtCore.QDateTime(when.year, when.month, when.day, when.hour, when.minute)
    return locale.toString(stamp, "d MMM HH:mm")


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
