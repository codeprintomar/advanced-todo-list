"""The phone page: the task list that lives on the phone, shown read-only.

This build can read the phone list and cannot change it. The page says so in
one line, keeps the key sealed on this machine, and never writes anything back.
"""
import datetime

from PyQt5 import QtCore, QtWidgets

from . import pairing, sync, sync_api, sync_key, theme
from .i18n import month_name, tr


def _day_label(day):
    """9 ديسمبر in Arabic, 9 Dec in English, never a mix of the two."""
    return "%d %s" % (day.day, month_name(day.month))


def _when_label(stamp):
    """The last pull, in the language the window is in."""
    try:
        parsed = datetime.datetime.fromisoformat(str(stamp))
    except ValueError:
        return str(stamp)
    return "%s · %s" % (_day_label(parsed.date()), parsed.strftime("%H:%M"))


class _PullThread(QtCore.QThread):
    """One read, off the interface thread so the window never freezes."""

    finished_ok = QtCore.pyqtSignal(object)
    failed = QtCore.pyqtSignal(object)

    def __init__(self, parent=None):
        super().__init__(parent)

    def run(self):
        try:
            state = sync_api.fetch_state()
        except sync_api.SyncError as error:
            self.failed.emit(error)
            return
        except Exception as error:                    # never take the window down
            self.failed.emit(sync_api.SyncError("server", str(error)))
            return
        self.finished_ok.emit(state)


class PhonePage(QtWidgets.QWidget):
    """Status, the key, four counts, and the phone's tasks as they are."""

    def __init__(self, theme_name="dark", parent=None):
        super().__init__(parent)
        self.theme_name = theme_name
        self._thread = None
        self._build()
        self.show_cache()

    # ---- building --------------------------------------------------------
    def _card(self, palette, margins=(24, 20, 24, 20), name="PhoneCard"):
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

    def _button(self, palette, text, handler, ghost=True):
        button = QtWidgets.QPushButton(text)
        button.setObjectName("GhostButton" if ghost else "PrimaryButton")
        button.setCursor(QtCore.Qt.PointingHandCursor)
        button.setStyleSheet("padding: 7px 14px; font-size: 9pt;")
        button.clicked.connect(handler)
        return button

    def _build(self):
        palette = theme.palette(self.theme_name)

        shell = QtWidgets.QVBoxLayout(self)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)
        area = QtWidgets.QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QtWidgets.QFrame.NoFrame)
        area.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        shell.addWidget(area)

        content = QtWidgets.QWidget()
        content.setStyleSheet("background: transparent;")
        area.setWidget(content)

        outer = QtWidgets.QVBoxLayout(content)
        outer.setContentsMargins(0, 0, 6, 0)
        outer.setSpacing(14)

        # status, the key and the buttons ----------------------------------
        card, box = self._card(palette)
        head = QtWidgets.QHBoxLayout()
        head.setSpacing(10)
        self.status_label = QtWidgets.QLabel("")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("color: %s; font-size: 9.5pt;" % palette["mute"])
        head.addWidget(self.status_label, 1)
        self.refresh_btn = self._button(palette, tr("phone_refresh"), self.refresh)
        head.addWidget(self.refresh_btn)
        self.unlink_btn = self._button(palette, tr("phone_unlink"), self.unlink)
        head.addWidget(self.unlink_btn)
        box.addLayout(head)

        key_row = QtWidgets.QHBoxLayout()
        key_row.setSpacing(8)
        self.key_label = QtWidgets.QLabel(tr("phone_key"))
        self.key_label.setStyleSheet("color: %s; font-size: 9pt;" % palette["dim"])
        key_row.addWidget(self.key_label)
        self.key_edit = QtWidgets.QLineEdit()
        self.key_edit.setEchoMode(QtWidgets.QLineEdit.Password)
        self.key_edit.setPlaceholderText(tr("phone_key_hint"))
        self.key_edit.setStyleSheet(
            "QLineEdit { background: %s; color: %s; border: 1px solid %s;"
            " border-radius: 9px; padding: 6px 10px; font-size: 9pt; }"
            % (palette["bg2"], palette["ink"], palette["line"]))
        key_row.addWidget(self.key_edit, 1)
        self.link_btn = self._button(palette, tr("phone_link"), self.link)
        key_row.addWidget(self.link_btn)
        self.make_btn = self._button(palette, tr("phone_make_code"), self.make_code)
        key_row.addWidget(self.make_btn)
        box.addLayout(key_row)

        self.store_label = QtWidgets.QLabel("")
        self.store_label.setStyleSheet("color: %s; font-size: 9pt;" % palette["dim"])
        box.addWidget(self.store_label)

        self.note_label = QtWidgets.QLabel(tr("phone_readonly"))
        self.note_label.setWordWrap(True)
        self.note_label.setStyleSheet("color: %s; font-size: 9pt;" % palette["amber"])
        box.addWidget(self.note_label)

        self.notice = QtWidgets.QLabel("")
        self.notice.setWordWrap(True)
        self.notice.setVisible(False)
        box.addWidget(self.notice)
        outer.addWidget(card)

        # the counts -------------------------------------------------------
        tiles = QtWidgets.QHBoxLayout()
        tiles.setSpacing(12)
        self.tile_values = {}
        for key, label in (("total", tr("phone_total")), ("open", tr("phone_open")),
                           ("done", tr("phone_done")), ("starred", tr("phone_starred"))):
            self.tile_values[key] = self._tile(tiles, palette, label)
        outer.addLayout(tiles)

        # the list ---------------------------------------------------------
        list_card, list_box = self._card(palette, (22, 18, 22, 18), "PhoneListCard")
        self.list_title = self._section_title(palette, tr("phone_list"))
        list_box.addWidget(self.list_title)
        self.rows_box = QtWidgets.QVBoxLayout()
        self.rows_box.setSpacing(6)
        list_box.addLayout(self.rows_box)
        outer.addWidget(list_card)
        outer.addStretch(1)

    def _tile(self, row, palette, label):
        card = QtWidgets.QFrame()
        card.setObjectName("PhoneStat")
        card.setStyleSheet(
            "QFrame#PhoneStat { background: %s; border: 1px solid %s;"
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
        cache = sync_api.read_cache() if cache is None else cache
        palette = theme.palette(self.theme_name)
        items = sync.rows(cache)
        counts = sync.summarise(items)

        for key, value in self.tile_values.items():
            value.setText(str(counts.get(key, 0)))

        fetched = str(cache.get("fetched_at") or "")
        linked = sync_key.has_key()
        if linked:
            self.status_label.setText(tr("phone_linked", host=sync_api.host()))
        else:
            self.status_label.setText(tr("phone_not_linked"))
        self.store_label.setText(tr("phone_store_sealed") if sync_key.storage_kind() == "sealed"
                                 else tr("phone_store_plain"))
        self.store_label.setVisible(linked)
        self.key_label.setVisible(not linked)
        self.key_edit.setVisible(not linked)
        self.link_btn.setVisible(not linked)
        self.make_btn.setVisible(not linked)
        self.unlink_btn.setVisible(linked)
        self.refresh_btn.setEnabled(linked and self._thread is None)

        rev = cache.get("rev")
        if fetched:
            stamp = tr("phone_last_pull", when=_when_label(fetched))
            if rev is not None:
                stamp = "%s · %s" % (stamp, tr("phone_rev", rev=rev))
            self.list_title.setText("%s  ·  %s" % (tr("phone_list"), stamp))
        else:
            self.list_title.setText(tr("phone_list"))

        self._fill_rows(items, palette)
        if error is not None:
            self._show_error(error, fetched)

    def _fill_rows(self, items, palette):
        while self.rows_box.count():
            item = self.rows_box.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        if not items:
            empty = QtWidgets.QLabel(tr("phone_empty") if sync_key.has_key()
                                     else tr("phone_hint"))
            empty.setWordWrap(True)
            empty.setStyleSheet("color: %s; font-size: 9.5pt;" % palette["dim"])
            self.rows_box.addWidget(empty)
            return
        for name, group in sync.grouped(items):
            if name:
                heading = QtWidgets.QLabel(name)
                heading.setStyleSheet("color: %s; font-size: 9pt; font-weight: 700;"
                                      " margin-top: 6px;" % palette["mute"])
                self.rows_box.addWidget(heading)
            for row in group:
                self.rows_box.addWidget(self._row_widget(row, palette))

    def _row_widget(self, row, palette):
        holder = QtWidgets.QWidget()
        line = QtWidgets.QHBoxLayout(holder)
        line.setContentsMargins(0, 4, 0, 4)
        line.setSpacing(10)

        mark = QtWidgets.QLabel("✓" if row["done"] else "•")
        mark.setFixedWidth(16)
        mark.setStyleSheet("color: %s; font-size: 10pt; font-weight: 700;"
                           % (palette["green"] if row["done"] else palette["dim"]))
        line.addWidget(mark)

        title = QtWidgets.QLabel(row["title"])
        title.setWordWrap(True)
        colour = palette["dim"] if row["done"] else palette["ink"]
        weight = "400" if row["done"] else "600"
        strike = " text-decoration: line-through;" if row["done"] else ""
        title.setStyleSheet("color: %s; font-size: 9.5pt; font-weight: %s;%s"
                            % (colour, weight, strike))
        line.addWidget(title, 1)

        if row["steps_total"]:
            steps = QtWidgets.QLabel(tr("phone_steps", done=row["steps_done"],
                                        total=row["steps_total"]))
            steps.setStyleSheet("color: %s; font-size: 8.5pt;" % palette["dim"])
            line.addWidget(steps)

        if row["star"]:
            star = QtWidgets.QLabel("★")
            star.setStyleSheet("color: %s; font-size: 10pt;" % palette["amber"])
            line.addWidget(star)

        due = QtWidgets.QLabel(_day_label(row["due"]) if row["due"] else "")
        due.setStyleSheet("color: %s; font-size: 8.5pt;" % palette["mute"])
        due.setMinimumWidth(64)
        due.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        line.addWidget(due)
        return holder

    def _show_error(self, error, fetched):
        palette = theme.palette(self.theme_name)
        if error.kind == "no_key":
            message = tr("phone_hint")
        elif error.kind == "auth":
            message = tr("phone_err_auth")
        elif error.kind == "not_found":
            message = tr("phone_err_notfound")
        elif error.kind == "revoked":
            message = tr("phone_err_revoked")
        elif error.kind == "network":
            message = tr("phone_err_network", detail=error.detail)
        elif error.kind == "bad_data":
            message = tr("phone_err_bad")
        else:
            message = tr("phone_err_server", detail=error.detail)
        if fetched:
            message = "%s\n%s" % (message, tr("phone_stale", when=_when_label(fetched)))
        self._notice(palette["amber"], message)

    def _notice(self, colour, message):
        palette = theme.palette(self.theme_name)
        self.notice.setStyleSheet(
            "color: %s; background: %s; border: 1px solid %s; border-radius: 10px;"
            " padding: 10px 12px; font-size: 9.5pt;"
            % (colour, palette["bg2"], palette["line"]))
        self.notice.setText(message)
        self.notice.setVisible(True)

    # ---- linking, reading, unlinking ------------------------------------
    def link(self):
        pasted = self.key_edit.text().strip()
        if not pasted:
            self._notice(theme.palette(self.theme_name)["amber"], tr("phone_no_key"))
            return
        key, base = sync_api.parse_link(pasted)
        if not key:
            self._notice(theme.palette(self.theme_name)["amber"], tr("phone_link_nokey"))
            return
        sync_key.save_key(key)
        if base:
            sync_api.save_base(base)
        self.key_edit.clear()
        self.notice.setVisible(False)
        self.show_cache()
        self.refresh()

    def make_code(self):
        """The other direction: make the code here for the phone to accept."""
        code = pairing.generate()
        sync_key.save_key(code)
        sync_api.save_base(pairing.SITE)
        sync_api.clear_cache()
        self.notice.setVisible(False)
        self.show_cache()
        box = QtWidgets.QMessageBox(self)
        box.setWindowTitle(tr("phone_make_code"))
        box.setText(tr("phone_code_ready", code=code))
        box.setInformativeText(tr("phone_code_hint"))
        copy_btn = box.addButton(tr("phone_copy_code"), QtWidgets.QMessageBox.ActionRole)
        box.addButton(tr("close"), QtWidgets.QMessageBox.RejectRole)
        box.exec_()
        if box.clickedButton() is copy_btn:
            QtWidgets.QApplication.clipboard().setText(code)
        self.refresh()

    def unlink(self):
        sync_key.clear_key()
        sync_api.save_base("")
        sync_api.clear_cache()
        self.notice.setVisible(False)
        self.show_cache()

    def refresh(self):
        if self._thread is not None or not sync_key.has_key():
            return
        self.refresh_btn.setEnabled(False)
        self.status_label.setText(tr("phone_pulling"))
        self.notice.setVisible(False)
        self._thread = _PullThread(self)
        self._thread.finished_ok.connect(self._on_done)
        self._thread.failed.connect(self._on_failed)
        self._thread.finished.connect(self._on_thread_finished)
        self._thread.start()

    def _on_done(self, state):
        try:
            cache = sync_api.write_cache(state)
        except OSError as error:
            self._on_failed(sync_api.SyncError("server", str(error)))
            return
        self.show_cache(cache)

    def _on_failed(self, error):
        if error.kind in ("revoked", "not_found"):
            # Nothing is behind this code any more. Keeping the last copy on
            # screen would show tasks the phone has already cancelled.
            sync_api.clear_cache()
        self.show_cache(error=error)

    def _on_thread_finished(self):
        self._thread = None
        self.refresh_btn.setEnabled(sync_key.has_key())
