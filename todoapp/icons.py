"""Bundled SVG icons, rendered at the colour and size the widget needs."""
import os

from PyQt5 import QtCore, QtGui, QtSvg

from . import config

_cache = {}


def _renderer(name, color):
    path = config.icon_path(name)
    with open(path, "r", encoding="utf-8") as f:
        data = f.read().replace("currentColor", color)
    return QtSvg.QSvgRenderer(QtCore.QByteArray(data.encode("utf-8")))


def pixmap(name, color="#F4F7FF", size=20, ratio=2):
    """A crisp pixmap of a bundled icon (rendered at 2x for HiDPI)."""
    key = ("pm", name, color, size, ratio)
    if key in _cache:
        return _cache[key]
    renderer = _renderer(name, color)
    pm = QtGui.QPixmap(int(size * ratio), int(size * ratio))
    pm.fill(QtCore.Qt.transparent)
    painter = QtGui.QPainter(pm)
    painter.setRenderHint(QtGui.QPainter.Antialiasing, True)
    renderer.render(painter)
    painter.end()
    pm.setDevicePixelRatio(ratio)
    _cache[key] = pm
    return pm


def icon(name, color="#F4F7FF", size=20):
    """A QIcon with 1x and 2x pixmaps, so small sizes stay sharp."""
    key = ("icon", name, color, size)
    if key in _cache:
        return _cache[key]
    value = QtGui.QIcon()
    value.addPixmap(pixmap(name, color, size, ratio=1))
    value.addPixmap(pixmap(name, color, int(round(size * 1.5)), ratio=1))
    value.addPixmap(pixmap(name, color, size, ratio=2))
    _cache[key] = value
    return value


def themed_icon(name, theme_name, size=20, role="ink"):
    from . import theme
    return icon(name, theme.palette(theme_name)[role], size)


def logo_pixmap(size=40):
    key = ("logo", size)
    if key in _cache:
        return _cache[key]
    path = config.asset("logo.svg")
    with open(path, "r", encoding="utf-8") as f:
        data = f.read()
    renderer = QtSvg.QSvgRenderer(QtCore.QByteArray(data.encode("utf-8")))
    pm = QtGui.QPixmap(size * 2, size * 2)
    pm.fill(QtCore.Qt.transparent)
    painter = QtGui.QPainter(pm)
    painter.setRenderHint(QtGui.QPainter.Antialiasing, True)
    renderer.render(painter)
    painter.end()
    pm.setDevicePixelRatio(2)
    _cache[key] = pm
    return pm


def app_icon():
    path = config.asset("app.ico" if os.name == "nt" else "logo.png")
    if os.path.exists(path):
        return QtGui.QIcon(path)
    return QtGui.QIcon(logo_pixmap(64))


def clear_cache():
    _cache.clear()
