"""The Toggl page: what the time entries say, worked out on this machine."""
import datetime

from PyQt5 import QtCore, QtWidgets

from . import theme, toggl_api
from .i18n import i18n, month_name, tr


def _day_label(day):
    """9 ديسمبر in Arabic, 9 Dec in English, never a mix of the two."""
    try:
        parsed = datetime.date.fromisoformat(str(day)[:10])
    except ValueError:
        return str(day)
    return "%d %s" % (parsed.day, month_name(parsed.month))


def _when_label(stamp):
    """The last pull, in the language the window is in."""
    try:
        parsed = datetime.datetime.fromisoformat(str(stamp))
    except ValueError:
        return str(stamp)
    return "%s · %s" % (_day_label(parsed.date()), parsed.strftime("%H:%M"))


class _FetchThread(QtCore.QThread):
    """One pull, off the interface thread so the window never freezes."""

    finished_ok = QtCore.pyqtSignal(object)
    failed = QtCore.pyqtSignal(object)

    def run(self):
        try:
            cache = toggl_api.refresh(force=True)
        except toggl_api.TogglError as error:
            self.failed.emit(error)
            return
        except Exception as error:                    # never take the window down
            self.failed.emit(toggl_api.TogglError("server", str(error)))
            return
        self.finished_ok.emit(cache)


class TogglPage(QtWidgets.QWidget):
    """Totals and lists from the entries in the cache, plus a manual refresh."""

    def __init__(self, theme_name="dark", parent=None):
        super().__init__(parent)
        self.theme_name = theme_name
        self._thread = None
        self._build()

    # ---- building --------------------------------------------------------
    def _card(self, palette, margins=(24, 20, 24, 20), name="TogglCard"):
        card = QtWidgets.QFrame()
        card.setObjectName(name)
        card.setStyleSheet(
            "QFrame#%s { background: %s; border: 1px solid %s; border-radius: 16px; }"
            % (name, palette["card"], palette["line"]))
        box = QtWidgets.QVBoxLayout(card)
        box.setContentsMargins(*margins)
        box.setSpacing(12)
        return card, box

    def _build(self):
        palette = theme.palette(self.theme_name)
        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 6, 0)
        outer.setSpacing(14)

        # status card ------------------------------------------------------
        card, box = self._card(palette)
        head = QtWidgets.QHBoxLayout()
        head.setSpacing(10)
        self.status_label = QtWidgets.QLabel("")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("color: %s; font-size: 9.5pt;" % palette["mute"])
        head.addWidget(self.status_label, 1)

        self.refresh_btn = QtWidgets.QPushButton(tr("toggl_refresh"))
        self.refresh_btn.setObjectName("GhostButton")
        self.refresh_btn.setCursor(QtCore.Qt.PointingHandCursor)
        self.refresh_btn.setStyleSheet("padding: 7px 14px; font-size: 9pt;")
        self.refresh_btn.clicked.connect(self.refresh)
        head.addWidget(self.refresh_btn)
        box.addLayout(head)

        self.last_label = QtWidgets.QLabel("")
        self.last_label.setStyleSheet("color: %s; font-size: 9pt;" % palette["dim"])
        box.addWidget(self.last_label)

        self.notice = QtWidgets.QLabel("")
        self.notice.setWordWrap(True)
        self.notice.setVisible(False)
        self.notice.setStyleSheet(
            "color: %s; background: %s; border: 1px solid %s; border-radius: 10px;"
            " padding: 10px 12px; font-size: 9.5pt;"
            % (palette["amber"], palette["bg2"], palette["line"]))
        box.addWidget(self.notice)
        outer.addWidget(card)

        # totals -----------------------------------------------------------
        totals = QtWidgets.QHBoxLayout()
        totals.setSpacing(12)
        self.today_value = self._stat(totals, tr("nav_today"))
        self.week_value = self._stat(totals, tr("toggl_week"))
        self.month_value = self._stat(totals, tr("toggl_month"))
        outer.addLayout(totals)

        # by day -----------------------------------------------------------
        day_card, day_box = self._card(palette, (22, 18, 22, 18), "TogglDayCard")
        day_title = QtWidgets.QLabel(tr("toggl_by_day"))
        day_title.setStyleSheet("color: %s; font-size: 9pt; font-weight: 700;"
                                " letter-spacing: 0.6px;" % palette["mute"])
        day_box.addWidget(day_title)
        self.day_rows = QtWidgets.QVBoxLayout()
        self.day_rows.setSpacing(8)
        day_box.addLayout(self.day_rows)
        outer.addWidget(day_card)

        # by task ----------------------------------------------------------
        task_card, task_box = self._card(palette, (22, 18, 22, 18), "TogglTaskCard")
        task_title = QtWidgets.QLabel(tr("toggl_by_task"))
        task_title.setStyleSheet("color: %s; font-size: 9pt; font-weight: 700;"
                                 " letter-spacing: 0.6px;" % palette["mute"])
        task_box.addWidget(task_title)
        self.task_rows = QtWidgets.QVBoxLayout()
        self.task_rows.setSpacing(8)
        task_box.addLayout(self.task_rows)
        outer.addWidget(task_card)
        outer.addStretch(1)

    def _stat(self, row, label):
        palette = theme.palette(self.theme_name)
        card = QtWidgets.QFrame()
        card.setObjectName("TogglStat")
        card.setStyleSheet(
            "QFrame#TogglStat { background: %s; border: 1px solid %s;"
            " border-radius: 14px; }" % (palette["card"], palette["line"]))
        card.setMinimumHeight(86)
        box = QtWidgets.QVBoxLayout(card)
        box.setContentsMargins(18, 14, 18, 14)
        box.setSpacing(4)
        value = QtWidgets.QLabel("—")
        value.setStyleSheet("color: %s; font-size: 18pt; font-weight: 700;" % palette["ink"])
        name = QtWidgets.QLabel(label)
        name.setStyleSheet("color: %s; font-size: 9pt;" % palette["dim"])
        box.addWidget(value)
        box.addWidget(name)
        row.addWidget(card, 1)
        return value

    # ---- showing what we have -------------------------------------------
    def show_cache(self, cache=None, error=None):
        cache = cache if cache is not None else toggl_api.read_cache()
        palette = theme.palette(self.theme_name)
        report = toggl_api.summarise(cache.get("entries") or [])
        self.today_value.setText(toggl_api.humanise(report["today"]))
        self.week_value.setText(toggl_api.humanise(report["week"]))
        self.month_value.setText(toggl_api.humanise(report["total"]))

        fetched = str(cache.get("fetched_at") or "")
        if fetched:
            self.last_label.setText(tr("toggl_last_pull", when=_when_label(fetched)))
        else:
            self.last_label.setText(tr("toggl_never"))

        if toggl_api.has_token():
            self.status_label.setText(tr("toggl_token_saved"))
        else:
            self.status_label.setText(tr("toggl_no_token"))
        self.refresh_btn.setEnabled(toggl_api.has_token() and self._thread is None)

        self._fill_rows(self.day_rows, [(_day_label(day), secs)
                                        for day, secs in report["by_day"]],
                        palette, empty=tr("toggl_empty"))
        self._fill_rows(self.task_rows, [(name or tr("toggl_no_description"), secs)
                                         for name, secs in report["by_task"]],
                        palette, empty=tr("toggl_empty"))

        if error is not None:
            self._show_error(error, fetched)
        else:
            self.notice.setVisible(False)

    def _show_error(self, error, fetched):
        palette = theme.palette(self.theme_name)
        if error.kind == "no_token":
            message = tr("toggl_no_token")
        elif error.kind == "auth":
            message = tr("toggl_err_auth")
        elif error.kind == "rate":
            message = tr("toggl_err_rate", n=max(1, error.blocked_minutes))
        elif error.kind == "network":
            message = tr("toggl_err_network", detail=error.detail)
        else:
            message = tr("toggl_err_server", detail=error.detail)
        if fetched:
            message = "%s\n%s" % (message, tr("toggl_stale",
                                              when=_when_label(fetched)))
        self.notice.setStyleSheet(
            "color: %s; background: %s; border: 1px solid %s; border-radius: 10px;"
            " padding: 10px 12px; font-size: 9.5pt;"
            % (palette["amber"], palette["bg2"], palette["line"]))
        self.notice.setText(message)
        self.notice.setVisible(True)

    def _fill_rows(self, layout, pairs, palette, empty=""):
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        if not pairs:
            label = QtWidgets.QLabel(empty)
            label.setStyleSheet("color: %s; font-size: 9.5pt;" % palette["dim"])
            layout.addWidget(label)
            return
        biggest = max(seconds for _name, seconds in pairs) or 1
        for name, seconds in pairs[:12]:
            row = QtWidgets.QWidget()
            line = QtWidgets.QHBoxLayout(row)
            line.setContentsMargins(0, 0, 0, 0)
            line.setSpacing(10)

            label = QtWidgets.QLabel(str(name))
            label.setStyleSheet("color: %s; font-size: 9.5pt;" % palette["ink"])
            label.setMinimumWidth(150)
            line.addWidget(label, 0)

            track = QtWidgets.QFrame()
            track.setFixedHeight(6)
            track.setStyleSheet("QFrame { background: %s; border-radius: 3px; }"
                                % palette["bg2"])
            track_box = QtWidgets.QHBoxLayout(track)
            track_box.setContentsMargins(0, 0, 0, 0)
            fill = QtWidgets.QFrame()
            fill.setStyleSheet("QFrame { background: %s; border-radius: 3px; }"
                               % palette["blue"])
            share = max(2, min(100, int(round(seconds * 100.0 / biggest))))
            track_box.addWidget(fill, share)
            track_box.addStretch(100 - share)
            line.addWidget(track, 1)

            value = QtWidgets.QLabel(toggl_api.humanise(seconds))
            value.setStyleSheet("color: %s; font-size: 9pt;" % palette["mute"])
            line.addWidget(value)
            layout.addWidget(row)

    # ---- pulling ---------------------------------------------------------
    def refresh(self):
        if self._thread is not None:
            return
        self.refresh_btn.setEnabled(False)
        self.status_label.setText(tr("toggl_pulling"))
        self.notice.setVisible(False)
        self._thread = _FetchThread(self)
        self._thread.finished_ok.connect(self._on_done)
        self._thread.failed.connect(self._on_failed)
        self._thread.finished.connect(self._on_thread_finished)
        self._thread.start()

    def _on_done(self, cache):
        self.show_cache(cache)

    def _on_failed(self, error):
        self.show_cache(error=error)

    def _on_thread_finished(self):
        self._thread = None
        self.refresh_btn.setEnabled(toggl_api.has_token())
