"""Sign-in window: the first thing a customer sees."""
from PyQt5 import QtCore, QtGui, QtWidgets

from . import config, icons, theme
from .i18n import i18n, tr


class LoginWindow(QtWidgets.QWidget):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.settings = controller.settings
        self.user_manager = controller.user_manager
        self.theme_name = self.settings.get("theme")
        self.mode = "login"          # or "register"
        self.setWindowTitle(tr("app_name"))
        self.setWindowIcon(icons.app_icon())
        self.setMinimumSize(560, 680)
        self.resize(560, 700)
        self.setLayoutDirection(QtCore.Qt.RightToLeft if i18n.is_rtl else QtCore.Qt.LeftToRight)
        self._build()
        self.username_edit.setFocus()

    # ---- painting --------------------------------------------------------
    def paintEvent(self, event):
        palette = theme.palette(self.theme_name)
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing, True)
        rect = self.rect()
        gradient = QtGui.QLinearGradient(rect.topLeft(), rect.bottomRight())
        gradient.setColorAt(0.0, QtGui.QColor(palette["bg2"]))
        gradient.setColorAt(0.55, QtGui.QColor(palette["bg"]))
        gradient.setColorAt(1.0, QtGui.QColor(palette["bg"]))
        painter.fillRect(rect, gradient)

        glow = QtGui.QRadialGradient(rect.center().x(), rect.height() * 0.12,
                                     rect.width() * 0.9)
        blue = QtGui.QColor(palette["blue"])
        blue.setAlpha(70 if self.theme_name == "dark" else 40)
        transparent = QtGui.QColor(palette["blue"])
        transparent.setAlpha(0)
        glow.setColorAt(0.0, blue)
        glow.setColorAt(1.0, transparent)
        painter.fillRect(rect, glow)

        violet = QtGui.QRadialGradient(rect.width() * 0.1, rect.height() * 0.95,
                                       rect.width() * 0.8)
        purple = QtGui.QColor(palette["purple2"])
        purple.setAlpha(60 if self.theme_name == "dark" else 26)
        fade = QtGui.QColor(palette["purple2"])
        fade.setAlpha(0)
        violet.setColorAt(0.0, purple)
        violet.setColorAt(1.0, fade)
        painter.fillRect(rect, violet)
        painter.end()

    # ---- layout ----------------------------------------------------------
    def _build(self):
        palette = theme.palette(self.theme_name)
        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(40, 28, 40, 26)
        outer.setSpacing(0)

        # top strip: language + theme
        top = QtWidgets.QHBoxLayout()
        top.setSpacing(8)
        top.addStretch(1)
        self.language_btn = QtWidgets.QPushButton(tr("language_switch"))
        self.language_btn.setCursor(QtCore.Qt.PointingHandCursor)
        self.language_btn.setStyleSheet(
            "QPushButton { color: %s; background: %s; border: 1px solid %s;"
            " border-radius: 9px; padding: 6px 12px; font-size: 9pt; }"
            "QPushButton:hover { color: %s; border-color: %s; }"
            % (palette["mute"], "transparent", palette["line"],
               palette["ink"], palette["line2"]))
        self.language_btn.clicked.connect(self._toggle_language)
        top.addWidget(self.language_btn)

        self.theme_btn = QtWidgets.QPushButton()
        self.theme_btn.setCursor(QtCore.Qt.PointingHandCursor)
        self.theme_btn.setToolTip(tr("switch_theme"))
        icon_name = "sun" if self.theme_name == "dark" else "moon"
        self.theme_btn.setIcon(icons.icon(icon_name, palette["mute"], 16))
        self.theme_btn.setFixedSize(32, 30)
        self.theme_btn.setStyleSheet(
            "QPushButton { background: transparent; border: 1px solid %s;"
            " border-radius: 9px; } QPushButton:hover { border-color: %s; }"
            % (palette["line"], palette["line2"]))
        self.theme_btn.clicked.connect(self._toggle_theme)
        top.addWidget(self.theme_btn)
        outer.addLayout(top)

        outer.addStretch(1)

        card = QtWidgets.QFrame()
        card.setObjectName("Card")
        card.setMinimumWidth(400)
        card.setMaximumWidth(440)
        card.setStyleSheet(
            "#Card { background: %s; border: 1px solid %s; border-radius: 20px; }"
            % (palette["card"], palette["line"]))
        shadow = QtWidgets.QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(48)
        shadow.setOffset(0, 14)
        shadow.setColor(QtGui.QColor(0, 0, 0, 110 if self.theme_name == "dark" else 40))
        card.setGraphicsEffect(shadow)
        outer.addWidget(card, 0, QtCore.Qt.AlignHCenter)

        inner = QtWidgets.QVBoxLayout(card)
        inner.setContentsMargins(34, 32, 34, 30)
        inner.setSpacing(16)

        mark = QtWidgets.QLabel()
        mark.setPixmap(icons.logo_pixmap(52))
        mark.setAlignment(QtCore.Qt.AlignCenter)
        inner.addWidget(mark)

        title = QtWidgets.QLabel(tr("app_name"))
        title.setObjectName("LoginTitle")
        title.setAlignment(QtCore.Qt.AlignCenter)
        inner.addWidget(title)

        self.subtitle = QtWidgets.QLabel(
            tr("login_subtitle") if self.mode == "login" else tr("register_subtitle"))
        self.subtitle.setObjectName("LoginSub")
        self.subtitle.setAlignment(QtCore.Qt.AlignCenter)
        inner.addWidget(self.subtitle)

        inner.addSpacing(4)

        self.username_edit = QtWidgets.QLineEdit()
        self.username_edit.setPlaceholderText(tr("username"))
        self.username_edit.addAction(icons.icon("user", palette["dim"], 16),
                                     QtWidgets.QLineEdit.LeadingPosition)
        self.username_edit.setText(self.settings.get("last_user") or "")
        self.username_edit.setMinimumHeight(44)
        inner.addWidget(self.username_edit)

        self.password_edit = QtWidgets.QLineEdit()
        self.password_edit.setPlaceholderText(tr("password"))
        self.password_edit.setEchoMode(QtWidgets.QLineEdit.Password)
        self.password_edit.addAction(icons.icon("lock", palette["dim"], 16),
                                     QtWidgets.QLineEdit.LeadingPosition)
        self.password_edit.setMinimumHeight(44)
        self.password_edit.returnPressed.connect(self._submit)
        inner.addWidget(self.password_edit)

        self.error_label = QtWidgets.QLabel("")
        self.error_label.setObjectName("Error")
        self.error_label.setWordWrap(True)
        self.error_label.setAlignment(QtCore.Qt.AlignCenter)
        self.error_label.setVisible(False)
        inner.addWidget(self.error_label)

        self.primary = QtWidgets.QPushButton(tr("sign_in") if self.mode == "login"
                                             else tr("create_account"))
        self.primary.setObjectName("PrimaryButton")
        self.primary.setCursor(QtCore.Qt.PointingHandCursor)
        self.primary.setMinimumHeight(46)
        self.primary.setDefault(True)
        self.primary.clicked.connect(self._submit)
        inner.addWidget(self.primary)

        self.switch_btn = QtWidgets.QPushButton(
            tr("no_account") if self.mode == "login" else tr("have_account"))
        self.switch_btn.setObjectName("LinkButton")
        self.switch_btn.setCursor(QtCore.Qt.PointingHandCursor)
        self.switch_btn.clicked.connect(self._switch_mode)
        inner.addWidget(self.switch_btn)

        outer.addStretch(1)

        footer = QtWidgets.QLabel(tr("about_line", app=config.APP_NAME,
                                     version=config.VERSION, author=config.AUTHOR))
        footer.setAlignment(QtCore.Qt.AlignCenter)
        footer.setStyleSheet("color: %s; font-size: 8.5pt;" % palette["dim"])
        outer.addWidget(footer)

    # ---- behaviour -------------------------------------------------------
    def _switch_mode(self):
        self.mode = "register" if self.mode == "login" else "login"
        self.subtitle.setText(tr("login_subtitle") if self.mode == "login"
                              else tr("register_subtitle"))
        self.primary.setText(tr("sign_in") if self.mode == "login" else tr("create_account"))
        self.switch_btn.setText(tr("no_account") if self.mode == "login" else tr("have_account"))
        self._show_error(None)
        self.password_edit.setFocus()

    def _toggle_language(self):
        self.controller.set_language("ar" if i18n.language == "en" else "en")

    def _toggle_theme(self):
        self.controller.set_theme("light" if self.theme_name == "dark" else "dark")

    def _show_error(self, key, **kwargs):
        if not key:
            self.error_label.setVisible(False)
            self.error_label.setText("")
            return
        self.error_label.setText(tr(key, **kwargs))
        self.error_label.setVisible(True)

    def _submit(self):
        username = self.username_edit.text().strip()
        password = self.password_edit.text()
        if not username or not password:
            self._show_error("err_empty")
            return
        if self.mode == "register":
            ok, key = self.user_manager.register(username, password)
            if not ok:
                self._show_error(key)
                return
            self.settings.set("last_user", username)
            self.controller.signed_in(username, created=True)
            return
        ok, key = self.user_manager.login(username, password)
        if not ok:
            self._show_error(key)
            return
        self.settings.set("last_user", username)
        self.controller.signed_in(username)
