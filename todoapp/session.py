"""Staying signed in for three months, the way he asked for.

He said: the program should ask for the password the first time only, then let
him in on its own, and after about three months ask again. So a successful
sign-in writes a small record beside the app: which account, until when, and a
fingerprint of the stored password. If the password changes, the record no
longer matches and the login screen comes back.
"""
import datetime
import hashlib
import json
import os

from . import config

DAYS = 90
NAME = "session.json"


def _path():
    return config.data_file(NAME)


def _fingerprint(stored_hash):
    """A one-way mark of the saved password hash, so a change invalidates it."""
    return hashlib.sha256(("advanced-todo-list:" + (stored_hash or "")).encode("utf-8")).hexdigest()


def remember(username, stored_hash, now=None):
    """Called after a real sign-in: this machine now trusts this account."""
    now = now or datetime.datetime.now()
    payload = {
        "user": username,
        "since": now.isoformat(timespec="seconds"),
        "until": (now + datetime.timedelta(days=DAYS)).isoformat(timespec="seconds"),
        "check": _fingerprint(stored_hash),
    }
    temp = _path() + ".tmp"
    try:
        with open(temp, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
        os.replace(temp, _path())
    except OSError:
        try:
            os.unlink(temp)
        except OSError:
            pass


def forget():
    try:
        os.unlink(_path())
    except OSError:
        pass


def _read():
    try:
        with open(_path(), "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def restore(user_manager, now=None):
    """The account to open straight into, or None to show the login screen."""
    now = now or datetime.datetime.now()
    data = _read()
    username = str(data.get("user") or "").strip()
    if not username or not user_manager.exists(username):
        return None
    try:
        until = datetime.datetime.fromisoformat(str(data.get("until") or ""))
    except ValueError:
        return None
    if until <= now:
        forget()
        return None
    if str(data.get("check") or "") != _fingerprint(user_manager.password_hash(username)):
        forget()
        return None
    return username


def days_left(now=None):
    """How long the saved sign-in still holds, for the settings line."""
    now = now or datetime.datetime.now()
    data = _read()
    try:
        until = datetime.datetime.fromisoformat(str(data.get("until") or ""))
    except ValueError:
        return 0
    return max(0, (until - now).days)
