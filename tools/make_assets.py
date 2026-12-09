"""Generate the app's icon set, logo and .ico from source SVG definitions.

Run from the repo root:  python tools/make_assets.py
Everything it writes is committed, so the build never needs this script.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICON_DIR = os.path.join(ROOT, "assets", "icons")
ASSET_DIR = os.path.join(ROOT, "assets")

# 24x24 stroke icons, drawn for this app. "currentColor" is replaced at runtime
# with the colour the widget needs.
STROKE = {
    "check": '<path d="M4.5 12.5 9.5 17.5 19.5 6.5"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "minus": '<path d="M5 12h14"/>',
    "trash": '<path d="M4 7h16M9.5 7V4.8h5V7M6.2 7l.9 12.4a1.6 1.6 0 0 0 1.6 1.5h6.6a1.6 1.6 0 0 0 1.6-1.5L18.8 7"/>'
             '<path d="M10.2 11v6.2M13.8 11v6.2"/>',
    "clock": '<circle cx="12" cy="12" r="8.2"/><path d="M12 7.4V12l3.4 2"/>',
    "search": '<circle cx="11" cy="11" r="6.4"/><path d="M15.8 15.8 20.5 20.5"/>',
    "sun": '<circle cx="12" cy="12" r="4.1"/><path d="M12 2.6v2.2M12 19.2v2.2M4.4 4.4l1.6 1.6M18 18l1.6 1.6M2.6 12h2.2M19.2 12h2.2M4.4 19.6 6 18M18 6l1.6-1.6"/>',
    "moon": '<path d="M20.4 14.6A8.6 8.6 0 0 1 9.4 3.6a8.6 8.6 0 1 0 11 11z"/>',
    "globe": '<circle cx="12" cy="12" r="8.6"/><path d="M3.6 12h16.8M12 3.4c2.4 2.4 3.6 5.4 3.6 8.6S14.4 18.2 12 20.6c-2.4-2.4-3.6-5.4-3.6-8.6S9.6 5.8 12 3.4z"/>',
    "user": '<circle cx="12" cy="8.2" r="3.7"/><path d="M4.8 20.4a7.4 7.4 0 0 1 14.4 0"/>',
    "lock": '<rect x="4.6" y="10.4" width="14.8" height="9.8" rx="2.4"/>'
            '<path d="M8.4 10.4V7.6a3.6 3.6 0 0 1 7.2 0v2.8"/>',
    "camera": '<path d="M4 8.6h3.1l1.5-2.2h6.8l1.5 2.2H20v10.2H4z"/><circle cx="12" cy="13.4" r="3.3"/>',
    "sheet": '<rect x="4.2" y="3.4" width="15.6" height="17.2" rx="2"/><path d="M4.2 9.2h15.6M4.2 14.8h15.6M10 3.4v17.2"/>',
    "pdf": '<path d="M6.2 3.4h7.4l4.2 4.2v13H6.2z"/><path d="M13.4 3.6v4.2h4.2"/><path d="M9 12.4h6M9 16h4.2"/>',
    "timer": '<circle cx="12" cy="13" r="7.6"/><path d="M12 9.4V13l2.6 1.6M9.4 2.8h5.2"/>',
    "settings": '<path d="M4 8.4h16M4 15.6h16"/><circle cx="9.2" cy="8.4" r="2.1"/><circle cx="15" cy="15.6" r="2.1"/>',
    "inbox": '<path d="M4 12.6 6.2 4.4h11.6L20 12.6v6.4a1.4 1.4 0 0 1-1.4 1.4H5.4A1.4 1.4 0 0 1 4 19z"/><path d="M4 12.6h4.4l1 2.2h5.2l1-2.2H20"/>',
    "calendar": '<rect x="4" y="5.2" width="16" height="15.4" rx="2"/><path d="M4 10.2h16M8.8 3.2v3.6M15.2 3.2v3.6"/>',
    "x": '<path d="M6.2 6.2 17.8 17.8M17.8 6.2 6.2 17.8"/>',
    "logout": '<path d="M14.6 3.8h3.8a1.6 1.6 0 0 1 1.6 1.6v13.2a1.6 1.6 0 0 1-1.6 1.6h-3.8"/><path d="M10.6 8 6.6 12l4 4M6.6 12h9.4"/>',
    "folder": '<path d="M3.8 7.2h5.4l1.8 2h9.2v9.4a1.4 1.4 0 0 1-1.4 1.4H5.2a1.4 1.4 0 0 1-1.4-1.4z"/>',
    "pencil": '<path d="M4.4 19.6h4L20 8l-4-4L4.4 15.6z"/><path d="M14.8 5.2 18.8 9.2"/>',
    "download": '<path d="M12 4v10M8 10.6l4 4 4-4M5 19.4h14"/>',
    "chevron-down": '<path d="M6.5 9.5 12 15l5.5-5.5"/>',
    "chevron-right": '<path d="M9.5 6.5 15 12l-5.5 5.5"/>',
    "sparkle": '<path d="M12 3.4l1.9 5.4 5.4 1.9-5.4 1.9L12 18l-1.9-5.4L4.7 10.7l5.4-1.9z"/>',
    "flame": '<path d="M12 3.4c3.4 3.6 5.6 6.2 5.6 9.4A5.6 5.6 0 0 1 12 20.6a5.6 5.6 0 0 1-5.6-7.8c0-1.6.8-3.4 2.4-5.2.4 1.6 1.2 2.6 2.2 3 .6-2.4.6-4.6 1-7.2z"/>',
    "layers": '<path d="M12 3.6 20.4 8 12 12.4 3.6 8z"/><path d="M3.6 12.4 12 16.8l8.4-4.4M3.6 16.4 12 20.8l8.4-4.4"/>',
    "target": '<circle cx="12" cy="12" r="8.4"/><circle cx="12" cy="12" r="4.4"/><circle cx="12" cy="12" r="1"/>',
}

TEMPLATE = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" '
    'fill="none" stroke="currentColor" stroke-width="{w}" stroke-linecap="round" '
    'stroke-linejoin="round">{body}</svg>\n'
)

LOGO = """<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#1E90FF"/>
      <stop offset="0.55" stop-color="#0A6CFF"/>
      <stop offset="1" stop-color="#7C5CFF"/>
    </linearGradient>
  </defs>
  <rect x="6" y="6" width="116" height="116" rx="30" fill="url(#g)"/>
  <path d="M36 66 L56 86 L94 44" fill="none" stroke="#FFFFFF" stroke-width="12"
        stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""


def write_svgs():
    os.makedirs(ICON_DIR, exist_ok=True)
    for name, body in STROKE.items():
        width = "2" if name in ("chevron-down", "chevron-right", "plus") else "1.7"
        path = os.path.join(ICON_DIR, name + ".svg")
        with open(path, "w", encoding="utf-8") as f:
            f.write(TEMPLATE.format(w=width, body=body))
    with open(os.path.join(ASSET_DIR, "logo.svg"), "w", encoding="utf-8") as f:
        f.write(LOGO)
    print("wrote %d svg icons + logo" % (len(STROKE) + 1))


def write_pngs():
    """Small raster helpers the stylesheet needs, plus the .ico."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt5 import QtCore, QtGui, QtWidgets, QtSvg

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)

    def render(svg_path, size, color, out_path):
        with open(svg_path, "r", encoding="utf-8") as f:
            data = f.read().replace("currentColor", color)
        renderer = QtSvg.QSvgRenderer(QtCore.QByteArray(data.encode("utf-8")))
        img = QtGui.QImage(size, size, QtGui.QImage.Format_ARGB32)
        img.fill(QtCore.Qt.transparent)
        painter = QtGui.QPainter(img)
        painter.setRenderHint(QtGui.QPainter.Antialiasing, True)
        renderer.render(painter)
        painter.end()
        img.save(out_path)
        return out_path

    render(os.path.join(ICON_DIR, "check.svg"), 14, "#FFFFFF",
           os.path.join(ICON_DIR, "check-white.png"))
    render(os.path.join(ICON_DIR, "chevron-down.svg"), 14, "#A7B2C8",
           os.path.join(ICON_DIR, "chevron-dark.png"))
    render(os.path.join(ICON_DIR, "chevron-down.svg"), 14, "#4A5878",
           os.path.join(ICON_DIR, "chevron-light.png"))

    sizes = [16, 24, 32, 48, 64, 128, 256]
    tmp = []
    for s in sizes:
        out = os.path.join(ASSET_DIR, "_logo_%d.png" % s)
        render(os.path.join(ASSET_DIR, "logo.svg"), s, "#1E90FF", out)
        tmp.append(out)
    from PIL import Image
    base = Image.open(tmp[-1]).convert("RGBA")
    base.save(os.path.join(ASSET_DIR, "app.ico"), sizes=[(s, s) for s in sizes])
    base.save(os.path.join(ASSET_DIR, "logo.png"))
    for p in tmp:
        os.remove(p)
    print("wrote png helpers, logo.png and app.ico")


if __name__ == "__main__":
    write_svgs()
    write_pngs()
