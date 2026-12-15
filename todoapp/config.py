"""App metadata, paths and small helpers shared by every module."""
import os
import sys

APP_NAME = "Advanced To-Do List"
APP_NAME_AR = "قائمة المهام المتقدمة"
APP_ID = "AdvancedTodoList"
VERSION = "2.1.0"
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


def install_dir():
    """The folder the program runs from: the exe's own folder once frozen."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def legacy_dir():
    """Where earlier builds kept everything: %APPDATA%\\AdvancedTodoList."""
    if os.name == "nt":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
    else:
        base = os.path.join(os.path.expanduser("~"), ".local", "share")
    return os.path.join(base, APP_ID)


def _writable(folder):
    probe = os.path.join(folder, ".atodo-write-test")
    try:
        with open(probe, "w", encoding="utf-8") as handle:
            handle.write("ok")
        os.unlink(probe)
        return True
    except OSError:
        return False


def data_dir():
    """Where the app keeps its files: in the folder it was installed to.

    He installs to D: and wants his account, his tasks and the saved sign-in in
    that same folder, so the program carries them with it. An install in a
    read-only place falls back to the old per-user folder instead.
    ATODO_DATA_DIR overrides both (used by the tests).
    """
    override = os.environ.get("ATODO_DATA_DIR")
    if override:
        path = override
    else:
        path = install_dir()
        if not _writable(path):
            path = legacy_dir()
    os.makedirs(path, exist_ok=True)
    return path


def data_file(name):
    return os.path.join(data_dir(), name)


LEGACY_FILES = ("users.json",)


LEGACY_FILES = ("users.json", "settings.json", "phone_key.bin", "phone_key.txt")

# Toggl was taken out of the program on his word ("شيل toggle. خالص").
# Anything an older build saved for it is deleted, not carried over.
REMOVED_FILES = ("toggl_token.txt", "toggl_cache.json")


def drop_removed_files():
    """Delete the files of features that no longer exist."""
    for name in REMOVED_FILES:
        try:
            os.unlink(os.path.join(data_dir(), name))
        except OSError:
            pass


def migrate_legacy_data():
    """Bring an older copy's files into the install folder, once.

    Two sources: %APPDATA%\\AdvancedTodoList (the portable builds) and the
    folder the program was started from. Nothing is overwritten, so running the
    new version never costs him his account or his tasks.
    """
    import glob
    import shutil

    target = data_dir()
    sources = [legacy_dir()]
    try:
        sources.append(os.getcwd())
    except OSError:
        pass
    patterns = list(LEGACY_FILES) + ["tasks_*.json"]
    for folder in sources:
        if not folder or os.path.abspath(folder) == os.path.abspath(target):
            continue
        for pattern in patterns:
            for src in glob.glob(os.path.join(folder, pattern)):
                dst = os.path.join(target, os.path.basename(src))
                if os.path.abspath(src) == os.path.abspath(dst):
                    continue
                if not os.path.exists(dst):
                    try:
                        shutil.copy2(src, dst)
                    except OSError:
                        pass
        avatars_src = os.path.join(folder, "avatars")
        avatars_dst = os.path.join(target, "avatars")
        if os.path.isdir(avatars_src) and not os.path.isdir(avatars_dst):
            try:
                shutil.copytree(avatars_src, avatars_dst)
            except OSError:
                pass
