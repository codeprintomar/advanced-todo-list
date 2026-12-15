"""The Toggl page: what the time entries say, worked out on this machine."""
import datetime
import os

from PyQt5 import QtCore, QtWidgets

from . import theme, toggl_api
from .i18n import month_name, tr, weekday_names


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


def _weekday_name(index):
    names = weekday_names()
    try:
        return names[(int(index) + 1) % 7]
    except (IndexError, ValueError):
        return str(index)


class _FetchThread(QtCore.QThread):
    """One pull, off the interface thread so the window never freezes."""

    finished_ok = QtCore.pyqtSignal(object)
    failed = QtCore.pyqtSignal(object)

    def __init__(self, start, end, parent=None):
        super().__init__(parent)
        self.start = start
        self.end = end

    def run(self):
        try:
            cache = toggl_api.refresh(force=True, start_date=self.start, end_date=self.end)
        except toggl_api.TogglError as error:
            self.failed.emit(error)
            return
        except Exception as error:                    # never take the window down
            self.failed.emit(toggl_api.TogglError("server", str(error)))
            return
        self.finished_ok.emit(cache)


class TogglPage(QtWidgets.QWidget):
    """Totals, leaders, insights and the entries behind them."""

    def __init__(self, theme_name="dark", parent=None):
        super().__init__(parent)
        self.theme_name = theme_name
        self._thread = None
        today = datetime.date.today()
        self.start_date = today - datetime.timedelta(days=29)
        self.end_date = today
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

    def _section_title(self, palette, text):
        label = QtWidgets.QLabel(text)
        label.setStyleSheet("color: %s; font-size: 9pt; font-weight: 700;"
                            " letter-spacing: 0.6px;" % palette["mute"])
        return label

    def _build(self):
        palette = theme.palette(self.theme_name)
        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 6, 0)
        outer.setSpacing(14)

        # status, range and the two buttons --------------------------------
        card, box = self._card(palette)
        head = QtWidgets.QHBoxLayout()
        head.setSpacing(10)
        self.status_label = QtWidgets.QLabel("")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("color: %s; font-size: 9.5pt;" % palette["mute"])
        head.addWidget(self.status_label, 1)

        self.export_btn = QtWidgets.QPushButton(tr("toggl_export"))
        self.export_btn.setObjectName("GhostButton")
        self.export_btn.setCursor(QtCore.Qt.PointingHandCursor)
        self.export_btn.setStyleSheet("padding: 7px 14px; font-size: 9pt;")
        self.export_btn.clicked.connect(self.export)
        head.addWidget(self.export_btn)

        self.refresh_btn = QtWidgets.QPushButton(tr("toggl_refresh"))
        self.refresh_btn.setObjectName("GhostButton")
        self.refresh_btn.setCursor(QtCore.Qt.PointingHandCursor)
        self.refresh_btn.setStyleSheet("padding: 7px 14px; font-size: 9pt;")
        self.refresh_btn.clicked.connect(self.refresh)
        head.addWidget(self.refresh_btn)
        box.addLayout(head)

        range_row = QtWidgets.QHBoxLayout()
        range_row.setSpacing(8)
        range_row.addWidget(self._dim_label(palette, tr("toggl_from")))
        self.from_edit = self._date_edit(palette, self.start_date)
        range_row.addWidget(self.from_edit)
        range_row.addWidget(self._dim_label(palette, tr("toggl_to")))
        self.to_edit = self._date_edit(palette, self.end_date)
        range_row.addWidget(self.to_edit)
        apply_btn = QtWidgets.QPushButton(tr("toggl_apply"))
        apply_btn.setObjectName("GhostButton")
        apply_btn.setCursor(QtCore.Qt.PointingHandCursor)
        apply_btn.setStyleSheet("padding: 6px 12px; font-size: 9pt;")
        apply_btn.clicked.connect(self._apply_range)
        range_row.addWidget(apply_btn)
        quick = QtWidgets.QPushButton(tr("toggl_last30"))
        quick.setObjectName("LinkButton")
        quick.setCursor(QtCore.Qt.PointingHandCursor)
        quick.clicked.connect(self._last_thirty)
        range_row.addWidget(quick)
        range_row.addStretch(1)
        box.addLayout(range_row)

        self.last_label = QtWidgets.QLabel("")
        self.last_label.setStyleSheet("color: %s; font-size: 9pt;" % palette["dim"])
        box.addWidget(self.last_label)

        self.range_note = QtWidgets.QLabel(tr("toggl_range_note"))
        self.range_note.setStyleSheet("color: %s; font-size: 9pt;" % palette["amber"])
        self.range_note.setVisible(False)
        box.addWidget(self.range_note)

        self.notice = QtWidgets.QLabel("")
        self.notice.setWordWrap(True)
        self.notice.setVisible(False)
        box.addWidget(self.notice)
        outer.addWidget(card)

        # totals -----------------------------------------------------------
        totals = QtWidgets.QHBoxLayout()
        totals.setSpacing(12)
        self.today_value = self._stat(totals, tr("nav_today"))
        self.week_value = self._stat(totals, tr("toggl_week"))
        self.range_value = self._stat(totals, tr("toggl_in_range"))
        outer.addLayout(totals)

        # the two leaders --------------------------------------------------
        leaders = QtWidgets.QHBoxLayout()
        leaders.setSpacing(12)
        leaders.addWidget(self._leader_card(palette, "TogglTopProject",
                                            tr("toggl_top_project"), "top_project_value",
                                            "top_project_meta"), 1)
        leaders.addWidget(self._leader_card(palette, "TogglTopSubject",
                                            tr("toggl_top_subject"), "top_subject_value",
                                            "top_subject_meta"), 1)
        outer.addLayout(leaders)

        # insights ---------------------------------------------------------
        insight_card, insight_box = self._card(palette, (22, 18, 22, 18), "TogglInsights")
        insight_box.addWidget(self._section_title(palette, tr("toggl_insights")))
        grid = QtWidgets.QGridLayout()
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(8)
        self.insight_values = {}
        rows = (("busiest_day", "toggl_busiest_day"), ("busiest_hour", "toggl_busiest_hour"),
                ("active_days", "toggl_active_days"), ("avg_session", "toggl_avg_session"),
                ("longest", "toggl_longest"), ("weekend", "toggl_weekend"))
        for index, (key, label_key) in enumerate(rows):
            name = self._dim_label(palette, tr(label_key))
            value = QtWidgets.QLabel("—")
            value.setStyleSheet("color: %s; font-size: 9.5pt; font-weight: 600;"
                                % palette["ink"])
            column = (index % 3) * 2
            grid.addWidget(name, index // 3, column)
            grid.addWidget(value, index // 3, column + 1)
            self.insight_values[key] = value
        insight_box.addLayout(grid)
        outer.addWidget(insight_card)

        # by day and by task -----------------------------------------------
        day_card, day_box = self._card(palette, (22, 18, 22, 18), "TogglDayCard")
        day_box.addWidget(self._section_title(palette, tr("toggl_by_day")))
        self.day_rows = QtWidgets.QVBoxLayout()
        self.day_rows.setSpacing(8)
        day_box.addLayout(self.day_rows)
        outer.addWidget(day_card)

        task_card, task_box = self._card(palette, (22, 18, 22, 18), "TogglTaskCard")
        task_box.addWidget(self._section_title(palette, tr("toggl_by_task")))
        self.task_rows = QtWidgets.QVBoxLayout()
        self.task_rows.setSpacing(8)
        task_box.addLayout(self.task_rows)
        outer.addWidget(task_card)
        outer.addStretch(1)

    def _dim_label(self, palette, text):
        label = QtWidgets.QLabel(text)
        label.setStyleSheet("color: %s; font-size: 9pt;" % palette["dim"])
        return label

    def _date_edit(self, palette, value):
        edit = QtWidgets.QDateEdit(QtCore.QDate(value.year, value.month, value.day))
        edit.setCalendarPopup(True)
        edit.setDisplayFormat("yyyy-MM-dd")
        edit.setStyleSheet(
            "QDateEdit { background: %s; color: %s; border: 1px solid %s;"
            " border-radius: 9px; padding: 5px 10px; font-size: 9pt; }"
            % (palette["bg2"], palette["ink"], palette["line"]))
        return edit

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

    def _leader_card(self, palette, name, title, value_attr, meta_attr):
        card, box = self._card(palette, (22, 18, 22, 18), name)
        box.addWidget(self._section_title(palette, title))
        value = QtWidgets.QLabel("—")
        value.setWordWrap(True)
        value.setStyleSheet("color: %s; font-size: 13pt; font-weight: 700;" % palette["ink"])
        meta = QtWidgets.QLabel("")
        meta.setStyleSheet("color: %s; font-size: 9pt;" % palette["dim"])
        box.addWidget(value)
        box.addWidget(meta)
        setattr(self, value_attr, value)
        setattr(self, meta_attr, meta)
        return card

    # ---- range -----------------------------------------------------------
    def _apply_range(self):
        start = self.from_edit.date().toPyDate()
        end = self.to_edit.date().toPyDate()
        if end < start:
            start, end = end, start
            self.from_edit.setDate(QtCore.QDate(start.year, start.month, start.day))
            self.to_edit.setDate(QtCore.QDate(end.year, end.month, end.day))
        self.start_date, self.end_date = start, end
        self.show_cache()

    def _last_thirty(self):
        today = datetime.date.today()
        self.start_date = today - datetime.timedelta(days=29)
        self.end_date = today
        self.from_edit.setDate(QtCore.QDate(self.start_date.year, self.start_date.month,
                                            self.start_date.day))
        self.to_edit.setDate(QtCore.QDate(self.end_date.year, self.end_date.month,
                                          self.end_date.day))
        self.show_cache()

    # ---- showing what we have -------------------------------------------
    def show_cache(self, cache=None, error=None):
        cache = cache if cache is not None else toggl_api.read_cache()
        palette = theme.palette(self.theme_name)
        entries = toggl_api.filter_entries(cache.get("entries") or [],
                                           self.start_date.isoformat(),
                                           self.end_date.isoformat())
        report = toggl_api.summarise(entries, project_names=cache.get("projects") or {})

        self.today_value.setText(toggl_api.humanise(report["today"]))
        self.week_value.setText(toggl_api.humanise(report["week"]))
        self.range_value.setText(toggl_api.humanise(report["total"]))

        project = report["top_project"][0] if report["top_project"] else None
        if project:
            self.top_project_value.setText(project[0])
            self.top_project_meta.setText(toggl_api.humanise(project[1]))
        else:
            self.top_project_value.setText(tr("toggl_no_project"))
            self.top_project_meta.setText("")

        subject = report["top_task"][0] if report["top_task"] else None
        if subject:
            self.top_subject_value.setText(subject[0] or tr("toggl_no_description"))
            self.top_subject_meta.setText(toggl_api.humanise(subject[1]))
        else:
            self.top_subject_value.setText(tr("toggl_no_subject"))
            self.top_subject_meta.setText("")

        busiest_day = report["busiest_day"]
        self.insight_values["busiest_day"].setText(
            _day_label(busiest_day[0]) if busiest_day[0] else "—")
        hour = report["busiest_hour"]
        self.insight_values["busiest_hour"].setText(
            tr("toggl_at", hour=hour[0]) if hour else "—")
        self.insight_values["active_days"].setText(str(report["active_days"]))
        self.insight_values["avg_session"].setText(
            toggl_api.humanise(report["average_session"]))
        self.insight_values["longest"].setText(
            toggl_api.humanise(report["longest_session"]))
        share = int(round(report["weekend_seconds"] * 100.0 / report["total"])) \
            if report["total"] else 0
        self.insight_values["weekend"].setText("%d%%" % share)

        fetched = str(cache.get("fetched_at") or "")
        if fetched:
            self.last_label.setText(tr("toggl_last_pull", when=_when_label(fetched)))
        else:
            self.last_label.setText(tr("toggl_never"))
        self.range_note.setVisible(bool(fetched) and not toggl_api.covers(
            cache, self.start_date.isoformat(), self.end_date.isoformat()))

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

    def _show_error(self, error, fetched):
        palette = theme.palette(self.theme_name)
        if error.kind == "no_token":
            message = tr("toggl_no_token")
        elif error.kind == "auth":
            message = tr("toggl_err_auth")
            if error.detail:
                message = "%s (%s)" % (message, error.detail)
        elif error.kind == "rate":
            message = tr("toggl_err_rate", n=max(1, error.blocked_minutes))
        elif error.kind == "network":
            message = tr("toggl_err_network", detail=error.detail)
        else:
            message = tr("toggl_err_server", detail=error.detail)
        if fetched:
            message = "%s\n%s" % (message, tr("toggl_stale", when=_when_label(fetched)))
        self._notice(palette["amber"], message)

    def _notice(self, colour, message):
        palette = theme.palette(self.theme_name)
        self.notice.setStyleSheet(
            "color: %s; background: %s; border: 1px solid %s; border-radius: 10px;"
            " padding: 10px 12px; font-size: 9.5pt;"
            % (colour, palette["bg2"], palette["line"]))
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

    # ---- export ----------------------------------------------------------
    def export(self):
        """A small menu: the entries as a spreadsheet, or the page as a report."""
        palette = theme.palette(self.theme_name)
        menu = QtWidgets.QMenu(self)
        menu.setLayoutDirection(self.layoutDirection())
        csv_action = menu.addAction(tr("toggl_export_csv"))
        pdf_action = menu.addAction(tr("toggl_export_pdf"))
        chosen = menu.exec_(self.export_btn.mapToGlobal(self.export_btn.rect().bottomLeft()))
        if chosen is csv_action:
            self.export_csv()
        elif chosen is pdf_action:
            self.export_pdf()

    def _range_entries(self):
        cache = toggl_api.read_cache()
        entries = toggl_api.filter_entries(cache.get("entries") or [],
                                           self.start_date.isoformat(),
                                           self.end_date.isoformat())
        return cache, entries

    def export_pdf(self):
        palette = theme.palette(self.theme_name)
        cache, entries = self._range_entries()
        if not entries:
            self._notice(palette["amber"], tr("toggl_empty"))
            return
        from . import export
        report = toggl_api.summarise(entries, project_names=cache.get("projects") or {})
        suggested = "toggl-%s-to-%s.pdf" % (self.start_date.isoformat(),
                                            self.end_date.isoformat())
        path = self._ask_path(suggested, "PDF (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        try:
            export.toggl_pdf(path, report, self.start_date.isoformat(),
                             self.end_date.isoformat(),
                             project_names=cache.get("projects") or {})
        except Exception as error:
            self._notice(palette["amber"], tr("toggl_export_failed", detail=str(error)))
            return
        self._notice(palette["green"], tr("toggl_export_done", path=path))

    def _ask_path(self, suggested, file_filter):
        folder = QtCore.QStandardPaths.writableLocation(
            QtCore.QStandardPaths.DocumentsLocation) or os.path.expanduser("~")
        path, _filter = QtWidgets.QFileDialog.getSaveFileName(
            self, tr("toggl_export"), os.path.join(folder, suggested), file_filter)
        return path

    def export_csv(self):
        palette = theme.palette(self.theme_name)
        cache, entries = self._range_entries()
        if not entries:
            self._notice(palette["amber"], tr("toggl_empty"))
            return
        suggested = "toggl-%s-to-%s.csv" % (self.start_date.isoformat(),
                                            self.end_date.isoformat())
        path = self._ask_path(suggested, "CSV (*.csv)")
        if not path:
            return
        if not path.lower().endswith(".csv"):
            path += ".csv"
        try:
            with open(path, "w", encoding="utf-8-sig", newline="") as handle:
                handle.write(toggl_api.to_csv(entries, cache.get("projects") or {}))
        except OSError as error:
            self._notice(palette["amber"], tr("toggl_export_failed", detail=str(error)))
            return
        self._notice(palette["green"], tr("toggl_export_done", path=path))

    # ---- pulling ---------------------------------------------------------
    def refresh(self):
        if self._thread is not None:
            return
        self.refresh_btn.setEnabled(False)
        self.status_label.setText(tr("toggl_pulling"))
        self.notice.setVisible(False)
        self._thread = _FetchThread(self.start_date.isoformat(),
                                    self.end_date.isoformat(), self)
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

    def auto_refresh(self):
        """Pull once on its own when the page opens with a token and no fresh data.

        He pasted a token and expected the numbers to be there; making him find
        the Refresh button first is what "the data doesn't arrive" felt like.
        """
        if self._thread is not None or not toggl_api.has_token():
            return
        cache = toggl_api.read_cache()
        stamp = str(cache.get("fetched_at") or "")
        if stamp:
            try:
                age = (datetime.datetime.now()
                       - datetime.datetime.fromisoformat(stamp)).total_seconds()
            except ValueError:
                age = None
            if age is not None and age < toggl_api.CACHE_SECONDS:
                return
        self.refresh()
