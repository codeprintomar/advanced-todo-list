# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller recipe for Advanced To-Do List.

Build with:  pyinstaller --noconfirm --clean AdvancedTodoList.spec
Result:      dist/AdvancedTodoList.exe  (single file, no console window)
"""

block_cipher = None

datas = [
    ("assets", "assets"),
]

hiddenimports = [
    "PyQt5.QtSvg",
    "plyer.platforms.win.notification",
]

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "PyQt5.QtWebEngineWidgets",
        "PyQt5.QtQuick",
        "PyQt5.QtQml",
        "PyQt5.QtMultimedia",
        "PyQt5.QtBluetooth",
        "PyQt5.QtNetworkAuth",
        "PyQt5.QtDesigner",
        "PyQt5.QtXmlPatterns",
        "matplotlib",
        "numpy",
        "pandas",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

# The software OpenGL fallback DLL is ~19 MB and Qt widgets never need it on a
# machine with any working GL/D3D path: ANGLE (libEGL/libGLESv2) and
# d3dcompiler_47 stay in the bundle. Dropping it keeps the download small.
_drop_binaries = (
    "opengl32sw", "d3dcompiler_47", "libegl.dll", "libglesv2.dll",
    "qt5quick.dll", "qt5qml.dll", "qt5qmlmodels.dll", "qwebgl.dll", "qminimal.dll",
)
a.binaries = [
    b for b in a.binaries
    if not any(d in b[0].replace("\\", "/").lower() for d in _drop_binaries)
]
# Qt's own translation catalogues are unused: the app ships its own English and
# Arabic strings.
a.datas = [
    d for d in a.datas
    if "/translations/" not in d[0].replace("\\", "/").lower()
]

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="AdvancedTodoList",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="assets/app.ico",
    version="version_info.txt",
)
