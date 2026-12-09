"""Palettes, stylesheet and font handling.

The colours come from the CodePrint product family: near-black navy grounds,
an electric blue as the working accent, and violet as the secondary accent.
"""
import os
from string import Template

from PyQt5 import QtGui, QtWidgets

from . import config

DARK = {
    "name": "dark",
    "bg": "#050913",
    "bg2": "#0A111F",
    "card": "#0D1626",
    "card2": "#101B2E",
    "field": "#0A1322",
    "ink": "#F4F7FF",
    "mute": "#A7B2C8",
    "dim": "#6C7A94",
    "line": "rgba(52, 110, 210, 0.28)",
    "line2": "rgba(70, 140, 255, 0.55)",
    "blue": "#1E90FF",
    "blue2": "#0A6CFF",
    "purple": "#8B7BFF",
    "purple2": "#7C5CFF",
    "green": "#34D399",
    "amber": "#F2B84B",
    "red": "#FF6B8A",
    "hover": "rgba(30, 144, 255, 0.10)",
    "active": "rgba(30, 144, 255, 0.16)",
    "chip_bg": "rgba(124, 92, 255, 0.16)",
    "chip_ink": "#B9AEFF",
    "shadow": "rgba(0, 0, 0, 0.55)",
    "chevron": "chevron-dark.png",
}

LIGHT = {
    "name": "light",
    "bg": "#F3F7FF",
    "bg2": "#FFFFFF",
    "card": "#FFFFFF",
    "card2": "#F7FAFF",
    "field": "#F3F7FF",
    "ink": "#0B1630",
    "mute": "#4A5878",
    "dim": "#7E8BA6",
    "line": "rgba(30, 90, 200, 0.18)",
    "line2": "rgba(30, 110, 255, 0.45)",
    "blue": "#0A6CFF",
    "blue2": "#0A6CFF",
    "purple": "#6D4AFF",
    "purple2": "#6D4AFF",
    "green": "#0E9F6E",
    "amber": "#B57B12",
    "red": "#D93B5E",
    "hover": "rgba(30, 110, 255, 0.07)",
    "active": "rgba(30, 110, 255, 0.12)",
    "chip_bg": "rgba(109, 74, 255, 0.10)",
    "chip_ink": "#5B3FE0",
    "shadow": "rgba(11, 22, 48, 0.10)",
    "chevron": "chevron-light.png",
}

THEMES = {"dark": DARK, "light": LIGHT}

FONT_AR = "Tajawal"
FONT_EN = "Segoe UI"

_QSS = Template("""
* { outline: 0; }

QWidget {
    color: $ink;
    font-size: 10pt;
}
QMainWindow, QDialog, #Page, #PageBody { background: $bg; }
#Sidebar { background: $bg2; }
#TopBar { background: transparent; }

QLabel { background: transparent; }
QLabel#BrandName { font-size: 12.5pt; font-weight: 700; color: $ink; }
QLabel#BrandSub { font-size: 8.5pt; color: $dim; letter-spacing: 0.4px; }
QLabel#PageTitle { font-size: 19pt; font-weight: 700; color: $ink; }
QLabel#PageSub { font-size: 9.5pt; color: $mute; }
QLabel#SectionLabel {
    font-size: 8pt; font-weight: 700; color: $dim; letter-spacing: 1.1px;
}
QLabel#Muted { color: $mute; }
QLabel#Dim { color: $dim; font-size: 9pt; }
QLabel#Error { color: $red; font-size: 9pt; }
QLabel#FieldLabel { color: $mute; font-size: 9pt; font-weight: 600; }
QLabel#TaskTitle { font-size: 10.5pt; color: $ink; }
QLabel#TaskTitleDone { font-size: 10.5pt; color: $dim; }
QLabel#EmptyTitle { font-size: 13pt; font-weight: 600; color: $ink; }
QLabel#EmptyHint { font-size: 9.5pt; color: $mute; }
QLabel#StatValue { font-size: 16pt; font-weight: 700; color: $ink; }
QLabel#StatLabel { font-size: 8.5pt; color: $dim; }
QLabel#LoginTitle { font-size: 17pt; font-weight: 700; color: $ink; }
QLabel#LoginSub { font-size: 10pt; color: $mute; }

#Card {
    background: $card;
    border: 1px solid $line;
    border-radius: 16px;
}
#TaskRow {
    background: $card;
    border: 1px solid $line;
    border-radius: 12px;
}
#TaskRow:hover { border: 1px solid $line2; background: $card2; }
#Composer {
    background: $card;
    border: 1px solid $line;
    border-radius: 14px;
}
#Divider { background: $line; border: none; }

QPushButton {
    background: transparent;
    border: none;
    color: $ink;
    padding: 8px 12px;
    border-radius: 10px;
}
QPushButton:hover { background: $hover; }
QPushButton:pressed { background: $active; }
QPushButton:disabled { color: $dim; }

QPushButton#PrimaryButton {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 $blue, stop:1 $blue2);
    color: #FFFFFF;
    font-weight: 700;
    font-size: 10pt;
    padding: 11px 20px;
    border-radius: 11px;
}
QPushButton#PrimaryButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #3AA0FF, stop:1 $purple2);
}
QPushButton#PrimaryButton:pressed { background: $blue2; }
QPushButton#PrimaryButton:disabled { background: $card2; color: $dim; }

QPushButton#GhostButton {
    background: transparent;
    border: 1px solid $line2;
    color: $ink;
    font-weight: 600;
    padding: 10px 18px;
    border-radius: 11px;
}
QPushButton#GhostButton:hover { background: $hover; border-color: $blue; }

QPushButton#LinkButton {
    color: $blue;
    font-size: 9pt;
    padding: 4px 2px;
    text-align: center;
}
QPushButton#LinkButton:hover { color: $purple; background: transparent; }

QPushButton#IconButton {
    padding: 6px;
    border-radius: 9px;
    background: transparent;
}
QPushButton#IconButton:hover { background: $hover; }
QPushButton#IconButton:pressed { background: $active; }
QPushButton#IconButton:checked { background: $active; }

QPushButton#NavButton {
    text-align: left;
    padding: 9px 11px;
    border-radius: 10px;
    color: $mute;
    font-size: 9.8pt;
    font-weight: 600;
}
QPushButton#NavButton:hover { background: $hover; color: $ink; }
QPushButton#NavButton:checked {
    background: $active;
    color: $ink;
}
QPushButton#NavButton:checked:hover { background: $active; }

QPushButton#CategoryButton {
    text-align: left;
    padding: 7px 11px;
    border-radius: 9px;
    color: $mute;
    font-size: 9.5pt;
}
QPushButton#CategoryButton:hover { background: $hover; color: $ink; }
QPushButton#CategoryButton:checked { background: $hover; color: $ink; font-weight: 600; }

QPushButton#DangerButton { color: $red; font-size: 9pt; }
QPushButton#DangerButton:hover { background: rgba(255, 107, 138, 0.12); }

QLineEdit, QComboBox, QDateEdit, QTimeEdit, QSpinBox, QPlainTextEdit {
    background: $field;
    border: 1px solid $line;
    border-radius: 10px;
    padding: 9px 12px;
    color: $ink;
    selection-background-color: $blue;
    selection-color: #FFFFFF;
}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QTimeEdit:focus,
QPlainTextEdit:focus {
    border: 1px solid $line2;
    background: $card;
}
QLineEdit:disabled, QComboBox:disabled { color: $dim; }
QLineEdit#SearchField { padding-left: 34px; }
QLineEdit#ComposerField {
    border: none;
    background: transparent;
    font-size: 10.5pt;
    padding: 10px 6px;
}
QLineEdit#ComposerField:focus { border: none; background: transparent; }

QComboBox::drop-down {
    border: none;
    width: 24px;
    subcontrol-origin: padding;
    subcontrol-position: center right;
}
QComboBox::down-arrow { image: url($chevron_path); width: 14px; height: 14px; }
QSpinBox { padding-right: 30px; }
QSpinBox::up-button {
    subcontrol-origin: border;
    subcontrol-position: top right;
    width: 22px;
    border: none;
    background: transparent;
    margin: 5px 4px 0 0;
}
QSpinBox::down-button {
    subcontrol-origin: border;
    subcontrol-position: bottom right;
    width: 22px;
    border: none;
    background: transparent;
    margin: 0 4px 5px 0;
}
QSpinBox::up-arrow { image: url($chevron_up_path); width: 11px; height: 11px; }
QPushButton:focus, QWidget:focus, QLabel:focus { outline: none; }
QPushButton:focus { border-color: $line2; }
QSpinBox::down-arrow { image: url($chevron_path); width: 11px; height: 11px; }
QComboBox QAbstractItemView {
    background: $card;
    border: 1px solid $line;
    border-radius: 10px;
    padding: 4px;
    color: $ink;
    selection-background-color: $active;
    selection-color: $ink;
    outline: 0;
}
QComboBox QAbstractItemView::item { padding: 7px 10px; border-radius: 7px; min-height: 22px; }

QCheckBox#TaskCheck { background: transparent; spacing: 0; }
QCheckBox#TaskCheck::indicator {
    width: 21px; height: 21px;
    border-radius: 7px;
    border: 1.6px solid $line2;
    background: transparent;
}
QCheckBox#TaskCheck::indicator:hover { border-color: $blue; }
QCheckBox#TaskCheck::indicator:checked {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 $blue, stop:1 $purple2);
    border: 1.6px solid $blue;
    image: url($check_path);
}

QCheckBox#StepCheck { background: transparent; spacing: 9px; color: $ink; font-size: 9.6pt; }
QCheckBox#StepCheck::indicator {
    width: 17px; height: 17px;
    border-radius: 6px;
    border: 1.5px solid $line2;
    background: transparent;
}
QCheckBox#StepCheck::indicator:hover { border-color: $blue; }
QCheckBox#StepCheck::indicator:checked {
    background: $blue;
    border: 1.5px solid $blue;
    image: url($check_path);
}

QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 4px 2px; }
QScrollBar::handle:vertical {
    background: $line; border-radius: 4px; min-height: 36px;
}
QScrollBar::handle:vertical:hover { background: $line2; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QScrollBar:horizontal { background: transparent; height: 10px; }
QScrollBar::handle:horizontal { background: $line; border-radius: 4px; min-width: 36px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }

QMenu {
    background: $card;
    border: 1px solid $line;
    border-radius: 12px;
    padding: 6px;
}
QMenu::item {
    padding: 8px 26px 8px 14px;
    border-radius: 8px;
    color: $ink;
}
QMenu::item:selected { background: $active; }
QMenu::separator { height: 1px; background: $line; margin: 5px 8px; }

QToolTip {
    background: $card;
    color: $ink;
    border: 1px solid $line;
    border-radius: 8px;
    padding: 6px 9px;
}

QMessageBox, QFileDialog { background: $bg; }
QMessageBox QLabel { color: $ink; }
QDialog QPushButton {
    border: 1px solid $line;
    padding: 9px 16px;
    border-radius: 10px;
    min-width: 78px;
}
QDialog QPushButton:hover { background: $hover; }
QDialog QPushButton:default {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 $blue, stop:1 $blue2);
    color: #FFFFFF; border: none; font-weight: 700;
}
QCalendarWidget QWidget { background: $card; color: $ink; }
QCalendarWidget QAbstractItemView {
    background: $card; color: $ink; selection-background-color: $blue;
    selection-color: #FFFFFF;
}
QCalendarWidget QToolButton { color: $ink; background: transparent; }
QToolButton { background: transparent; border: none; color: $ink; }
QToolButton:hover { background: $hover; border-radius: 8px; }
""")

_loaded_fonts = []


def load_fonts():
    """Register the bundled Arabic family (and keep Latin on the system face)."""
    if _loaded_fonts:
        return
    folder = config.asset("fonts")
    if not os.path.isdir(folder):
        return
    for name in sorted(os.listdir(folder)):
        if name.lower().endswith((".ttf", ".otf")):
            font_id = QtGui.QFontDatabase.addApplicationFont(os.path.join(folder, name))
            if font_id != -1:
                _loaded_fonts.extend(QtGui.QFontDatabase.applicationFontFamilies(font_id))


def font_family(language):
    if language == "ar":
        return FONT_AR
    return FONT_EN


def app_font(language, size=10):
    families = [font_family(language)]
    if language == "en":
        families += ["Inter", "Tajawal", "DejaVu Sans", "Arial"]
    else:
        families += ["Segoe UI", "Arial"]
    font = QtGui.QFont()
    font.setFamilies(families) if hasattr(font, "setFamilies") else font.setFamily(families[0])
    font.setPointSize(size)
    font.setStyleStrategy(QtGui.QFont.PreferAntialias)
    return font


def palette(name):
    return THEMES.get(name, DARK)


def stylesheet(theme_name, language):
    p = palette(theme_name)
    values = dict(p)
    values["chevron_path"] = config.asset("icons", p["chevron"]).replace("\\", "/")
    values["chevron_up_path"] = config.asset("icons", "chevron-up.svg").replace("\\", "/")
    values["check_path"] = config.asset("icons", "check-white.png").replace("\\", "/")
    qss = _QSS.substitute(values)
    if language == "ar":
        qss = qss.replace("font-family: Tajawal", "font-family: Tajawal")
    return qss


def color(name, theme_name):
    return QtGui.QColor(palette(theme_name)[name])


def importance_color(level, theme_name):
    p = palette(theme_name)
    return {
        0: p["dim"],
        1: p["green"],
        2: p["amber"],
        3: p["red"],
    }.get(level, p["dim"])


def importance_bg(level, theme_name):
    base = importance_color(level, theme_name)
    qcolor = QtGui.QColor(base)
    qcolor.setAlpha(28 if theme_name == "light" else 34)
    return qcolor


def apply_theme(app, theme_name, language):
    """Style the whole application (dialogs inherit it)."""
    app.setStyleSheet(stylesheet(theme_name, language))
    app.setFont(app_font(language))


CATEGORY_COLORS = ("#0091FF", "#FF709F", "#169790", "#914EFD", "#FF721E",
                   "#DB3636", "#F4B33F", "#00896C", "#C282FF", "#5C8DFF")


def category_color(name, theme_name="dark"):
    """A stable colour per category name, so calendar dots keep their meaning."""
    name = (name or "").strip().lower()
    if not name:
        return palette(theme_name)["blue"]
    index = sum((i + 1) * ord(ch) for i, ch in enumerate(name)) % len(CATEGORY_COLORS)
    return CATEGORY_COLORS[index]
