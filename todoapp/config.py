"""App metadata, paths and small helpers shared by every module."""
import os
import sys

APP_NAME = "Advanced To-Do List"
APP_NAME_AR = "قائمة المهام المتقدمة"
APP_ID = "AdvancedTodoList"
VERSION = "2.0.0"
AUTHOR = "CodePrint"


def _bundle_root():
    """Where read-only resources live, frozen (PyInstaller) or from source."""
    frozen = getattr(sys, "_MEIPASS", None)
    if frozen:
        return frozen
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def asset(*parts):
    return os.path.join(_bundle_root(), "assets", *parts)


def icon_path(name):
    return asset("icons", name + ".svg")


def data_dir():
    """Writable per-user folder. ATODO_DATA_DIR overrides it (used by tests)."""
    override = os.environ.get("ATODO_DATA_DIR")
    if override:
        path = override
    elif os.name == "nt":
        path = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), APP_ID)
    else:
        path = os.path.join(os.path.expanduser("~"), ".local", "share", APP_ID)
    os.makedirs(path, exist_ok=True)
    return path


def data_file(name):
    return os.path.join(data_dir(), name)


LEGACY_FILES = ("users.json",)


def migrate_legacy_data():
    """Earlier builds kept users.json / tasks_*.json next to the script.

    Copy those into the per-user data folder once, so existing accounts and
    tasks keep working after the upgrade.
    """
    import glob
    import shutil

    try:
        cwd = os.getcwd()
    except OSError:
        return
    patterns = ["users.json", "tasks_*.json"]
    for pattern in patterns:
        for src in glob.glob(os.path.join(cwd, pattern)):
            dst = data_file(os.path.basename(src))
            if os.path.abspath(src) == os.path.abspath(dst):
                continue
            if not os.path.exists(dst):
                try:
                    shutil.copy2(src, dst)
                except OSError:
                    pass
