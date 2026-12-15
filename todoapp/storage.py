"""Accounts, tasks and settings on disk.

Everything lives in one per-user folder (see config.data_dir) instead of next
to the program, so the app keeps working when it is installed read-only and
two Windows users do not share one set of files.

Passwords stay bcrypt-hashed. Older installs wrote plain bcrypt strings; those
load unchanged. If bcrypt is missing, a salted PBKDF2 hash is used instead.
"""
import datetime
import hashlib
import hmac
import json
import os
import re
import shutil
import tempfile
import uuid

from . import config

try:  # pragma: no cover - exercised by the build, not by tests
    import bcrypt
except ImportError:  # pragma: no cover
    bcrypt = None

PBKDF2_ROUNDS = 260000


def _read_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _write_json(path, payload):
    """Write atomically so a crash never leaves a half-written task list."""
    folder = os.path.dirname(path) or "."
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".tmp-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def hash_password(password):
    if bcrypt is not None:
        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("ascii")
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ROUNDS)
    return "pbkdf2$%d$%s$%s" % (PBKDF2_ROUNDS, salt.hex(), digest.hex())


def verify_password(password, stored):
    if not stored:
        return False
    if stored.startswith("pbkdf2$"):
        try:
            _, rounds, salt_hex, digest_hex = stored.split("$")
            digest = hashlib.pbkdf2_hmac(
                "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(rounds)
            )
            return hmac.compare_digest(digest.hex(), digest_hex)
        except (ValueError, TypeError):
            return False
    if bcrypt is None:
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8"), stored.encode("ascii"))
    except (ValueError, TypeError):
        return False


def safe_slug(name):
    slug = re.sub(r"[^A-Za-z0-9_.-]+", "_", name).strip("._") or "user"
    return slug[:48]


class UserManager:
    """users.json: username -> {password, profile_pic, created_at}."""

    def __init__(self):
        self.path = config.data_file("users.json")
        self.users = _read_json(self.path, {})
        if not isinstance(self.users, dict):
            self.users = {}

    def _save(self):
        _write_json(self.path, self.users)

    def exists(self, username):
        return username in self.users

    def register(self, username, password):
        username = (username or "").strip()
        if not username:
            return False, "err_empty"
        if username in self.users:
            return False, "err_user_exists"
        if len(password or "") < 4:
            return False, "err_short_password"
        self.users[username] = {
            "password": hash_password(password),
            "profile_pic": None,
            "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
        }
        self._save()
        return True, "account_created"

    def login(self, username, password):
        username = (username or "").strip()
        if not username or not password:
            return False, "err_empty"
        record = self.users.get(username)
        if not record:
            return False, "err_no_user"
        if verify_password(password, record.get("password")):
            return True, "welcome_back"
        return False, "err_bad_password"

    def password_hash(self, username):
        """The stored hash, for the saved sign-in's fingerprint. Never shown."""
        record = self.users.get(username) or {}
        return str(record.get("password") or "")

    # ---- profile picture -------------------------------------------------
    def avatar_path(self, username):
        record = self.users.get(username) or {}
        rel = record.get("profile_pic")
        if not rel:
            return None
        path = os.path.join(config.data_dir(), rel)
        return path if os.path.exists(path) else None

    def set_profile_pic(self, username, source_path):
        record = self.users.get(username)
        if record is None or not source_path:
            return None
        ext = os.path.splitext(source_path)[1].lower() or ".png"
        if ext not in (".png", ".jpg", ".jpeg", ".bmp", ".webp"):
            ext = ".png"
        folder = os.path.join(config.data_dir(), "avatars")
        os.makedirs(folder, exist_ok=True)
        target_rel = os.path.join("avatars", "%s%s" % (safe_slug(username), ext))
        target = os.path.join(config.data_dir(), target_rel)
        shutil.copyfile(source_path, target)
        record["profile_pic"] = target_rel
        self._save()
        return target


class Task:
    __slots__ = ("id", "text", "checked", "importance", "category", "reminders",
                 "due", "notes", "star", "subs", "repeat",
                 "created_at", "completed_at")

    def __init__(self, text, checked=False, importance=0, category="General",
                 reminders=None, id=None, created_at=None, completed_at=None,
                 due=None, notes="", star=False, subs=None, repeat=None):
        self.id = id or uuid.uuid4().hex[:12]
        self.text = text
        self.checked = bool(checked)
        self.importance = int(importance or 0)
        self.category = category or "General"
        self.reminders = list(reminders or [])
        self.due = due or None
        self.notes = notes or ""
        self.star = bool(star)
        self.subs = list(subs or [])
        self.repeat = repeat or None
        self.created_at = created_at or datetime.datetime.now().isoformat(timespec="seconds")
        self.completed_at = completed_at

    def to_dict(self):
        return {
            "id": self.id,
            "text": self.text,
            "checked": self.checked,
            "importance": self.importance,
            "category": self.category,
            "reminders": self.reminders,
            "due": self.due,
            "notes": self.notes,
            "star": self.star,
            "subs": self.subs,
            "repeat": self.repeat,
            "created_at": self.created_at,
            "completed_at": self.completed_at,
        }

    @staticmethod
    def from_dict(data):
        # Old files had no id/created_at and stored "importance" as 0..3.
        return Task(
            data.get("text", ""),
            data.get("checked", False),
            data.get("importance", 0),
            data.get("category", "General"),
            data.get("reminders", []),
            data.get("id"),
            data.get("created_at"),
            data.get("completed_at"),
            data.get("due"),
            data.get("notes", ""),
            data.get("star", False),
            data.get("subs", []),
            data.get("repeat"),
        )

    def sub_progress(self):
        steps = [s for s in (self.subs or []) if (s or {}).get("title")]
        done = sum(1 for s in steps if s.get("done"))
        return done, len(steps)

    def due_date(self):
        """The day this task belongs to: its own due date, else its first reminder."""
        if self.due:
            try:
                return datetime.date.fromisoformat(str(self.due)[:10])
            except ValueError:
                pass
        stamps = self.reminder_datetimes()
        return stamps[0].date() if stamps else None

    def reminder_datetimes(self):
        out = []
        for raw in self.reminders:
            try:
                out.append(datetime.datetime.strptime(raw, "%Y-%m-%d %H:%M:%S"))
            except ValueError:
                continue
        return out

    def next_reminder(self):
        stamps = sorted(self.reminder_datetimes())
        return stamps[0] if stamps else None

    def matches(self, query):
        """Search text, plus exact #tag matches (the original app's behaviour)."""
        if not query:
            return True
        q = query.strip().lower()
        if q.startswith("#"):
            tags = [w.lower() for w in self.text.split() if w.startswith("#")]
            return q in tags
        return q in self.text.lower() or q in self.category.lower()


class TaskManager:
    """tasks_<user>.json: {"tasks": [...], "categories": [...]}."""

    def __init__(self, username):
        self.username = username
        self.path = config.data_file("tasks_%s.json" % safe_slug(username))
        self.tasks = []
        self.categories = []
        self.focus = []          # finished focus sessions: {at, min, task}
        self.load()

    def load(self):
        raw = _read_json(self.path, None)
        self.tasks = []
        self.categories = []
        self.focus = []
        if raw is None:
            return
        if isinstance(raw, list):  # original format
            self.tasks = [Task.from_dict(item) for item in raw if isinstance(item, dict)]
            return
        if isinstance(raw, dict):
            self.tasks = [Task.from_dict(item) for item in raw.get("tasks", [])
                          if isinstance(item, dict)]
            self.categories = [str(c) for c in raw.get("categories", [])]
            self.focus = [item for item in raw.get("focus", []) if isinstance(item, dict)]

    def save(self):
        _write_json(self.path, {
            "version": 2,
            "tasks": [t.to_dict() for t in self.tasks],
            "categories": self.categories,
            "focus": self.focus[-400:],
        })

    # ---- tasks -----------------------------------------------------------
    def add(self, task):
        self.tasks.append(task)
        self.save()
        return task

    def remove(self, task_id):
        before = len(self.tasks)
        self.tasks = [t for t in self.tasks if t.id != task_id]
        if len(self.tasks) != before:
            self.save()

    def by_id(self, task_id):
        for task in self.tasks:
            if task.id == task_id:
                return task
        return None

    def set_checked(self, task_id, checked):
        task = self.by_id(task_id)
        if not task:
            return
        task.checked = bool(checked)
        task.completed_at = (
            datetime.datetime.now().isoformat(timespec="seconds") if checked else None
        )
        self.save()

    def apply_details(self, task_id, values):
        """Everything the details dialog can change, written in one save."""
        task = self.by_id(task_id)
        if not task:
            return
        for field in ("text", "notes", "category", "importance", "star", "due",
                      "subs", "repeat", "reminders"):
            if field in values:
                setattr(task, field, values[field])
        self.save()

    def toggle_sub(self, task_id, index):
        """Ticking the last step ticks the task, the way the phone app does."""
        task = self.by_id(task_id)
        if not task or not (0 <= index < len(task.subs or [])):
            return
        step = task.subs[index]
        step["done"] = not step.get("done")
        done, total = task.sub_progress()
        if total and done == total and not task.checked:
            task.checked = True
            task.completed_at = datetime.datetime.now().isoformat(timespec="seconds")
        elif total and done < total and task.checked:
            task.checked = False
            task.completed_at = None
        self.save()

    def set_due(self, task_id, day):
        task = self.by_id(task_id)
        if not task:
            return
        task.due = day.isoformat() if day else None
        self.save()

    def add_reminder(self, task_id, when):
        task = self.by_id(task_id)
        if not task:
            return
        task.reminders.append(when.strftime("%Y-%m-%d %H:%M:%S"))
        task.reminders.sort()
        self.save()

    def clear_reminder(self, task_id, raw):
        task = self.by_id(task_id)
        if not task:
            return
        if raw in task.reminders:
            task.reminders.remove(raw)
            self.save()

    # ---- categories ------------------------------------------------------
    def add_category(self, name):
        name = (name or "").strip()
        if not name:
            return None
        if name not in self.categories:
            self.categories.append(name)
            self.categories.sort(key=str.lower)
            self.save()
        return name

    def category_names(self):
        seen = {t.category for t in self.tasks if t.category}
        seen.update(self.categories)
        seen.add("General")
        return sorted(seen, key=str.lower)

    def category_counts(self):
        counts = {name: 0 for name in self.category_names()}
        for task in self.tasks:
            counts[task.category] = counts.get(task.category, 0) + 1
        return counts

    # ---- derived views ---------------------------------------------------
    def stats(self, goal=5, today=None):
        """What the progress page shows: done per day, the run of days, a streak."""
        today = today or datetime.date.today()
        done_by_day = {}
        for task in self.tasks:
            if not (task.checked and task.completed_at):
                continue
            try:
                day = datetime.date.fromisoformat(str(task.completed_at)[:10])
            except ValueError:
                continue
            done_by_day[day] = done_by_day.get(day, 0) + 1
        done_today = done_by_day.get(today, 0)
        week = []
        for back in range(6, -1, -1):
            day = today - datetime.timedelta(days=back)
            week.append((day, done_by_day.get(day, 0)))
        streak = 0
        for back in range(400):
            day = today - datetime.timedelta(days=back)
            if done_by_day.get(day, 0):
                streak += 1
            elif back:
                break
        heat = []
        start = today - datetime.timedelta(days=83)
        for index in range(84):
            day = start + datetime.timedelta(days=index)
            heat.append((day, done_by_day.get(day, 0)))
        return {
            "done_today": done_today,
            "goal": max(1, int(goal or 1)),
            "week": week,
            "streak": streak,
            "heat": heat,
            "total_done": sum(1 for t in self.tasks if t.checked),
            "total_open": sum(1 for t in self.tasks if not t.checked),
        }

    # ---- focus sessions --------------------------------------------------
    def add_focus(self, minutes, task_title=""):
        minutes = max(0, int(minutes))
        if minutes < 1:
            return None
        entry = {
            "at": datetime.datetime.now().isoformat(timespec="seconds"),
            "min": minutes,
            "task": task_title or "",
        }
        self.focus.append(entry)
        self.save()
        return entry

    def focus_total(self):
        return sum(int(item.get("min", 0) or 0) for item in self.focus)

    def focus_recent(self, limit=10):
        return list(reversed(self.focus[-limit:]))

    # ---- the home screen's groups ----------------------------------------
    def sorted_tasks(self, tasks, key="date"):
        """Order a list the way the person picked in settings."""
        items = list(tasks)
        if key == "alpha":
            items.sort(key=lambda t: (t.text or "").lower())
        elif key == "created":
            items.sort(key=lambda t: t.created_at or "", reverse=True)
        elif key == "manual":
            positions = {id(t): index for index, t in enumerate(self.tasks)}
            items.sort(key=lambda t: positions.get(id(t), 0))
        else:
            def stamp(task):
                day = task.due_date()
                if day is None:
                    return (task.checked, "9999-12-31 00:00", -task.importance,
                            task.created_at or "")
                reminder = task.next_reminder()
                clock = reminder.strftime("%H:%M") if reminder and reminder.date() == day else "00:00"
                return (task.checked, day.isoformat() + " " + clock, -task.importance,
                        task.created_at or "")
            items.sort(key=stamp)
        return items

    def buckets(self, today=None, sort="date", category=None, query=""):
        """Overdue / today / upcoming / finished today, for the home screen."""
        today = today or datetime.date.today()
        wanted = category if category and category != "all" else None
        tasks = [t for t in self.tasks
                 if (wanted is None or t.category == wanted) and t.matches(query)]
        open_tasks = [t for t in tasks if not t.checked]

        def day_of(task):
            return task.due_date()

        previous = [t for t in open_tasks if day_of(t) and day_of(t) < today]
        current = [t for t in open_tasks if not day_of(t) or day_of(t) == today]
        later = [t for t in open_tasks if day_of(t) and day_of(t) > today]
        done_today = [t for t in tasks
                      if t.checked and str(t.completed_at or "")[:10] == today.isoformat()]
        return {
            "prev": self.sorted_tasks(previous, sort),
            "today": self.sorted_tasks(current, sort),
            "future": self.sorted_tasks(later, sort),
            "done_today": self.sorted_tasks(done_today, sort),
        }

    def counts(self):
        total = len(self.tasks)
        done = sum(1 for t in self.tasks if t.checked)
        return done, total


class Settings:
    """App-level preferences (language, theme, Toggl path, last user)."""

    DEFAULTS = {
        "language": "en",
        "theme": "dark",
        "toggl_path": "",
        "last_user": "",
        "first_weekday": 5,   # Saturday, the way the week runs in Egypt
        "daily_goal": 5,
        "clock_24h": True,
        "sort": "date",       # date | created | alpha | manual
        "collapsed": {},      # which home sections are folded shut
    }

    def __init__(self):
        self.path = config.data_file("settings.json")
        self.data = dict(self.DEFAULTS)
        stored = _read_json(self.path, {})
        if isinstance(stored, dict):
            for key in self.DEFAULTS:
                if key in stored:
                    self.data[key] = stored[key]

    def get(self, key, default=None):
        return self.data.get(key, self.DEFAULTS.get(key, default))

    def set(self, key, value):
        self.data[key] = value
        self.save()

    def save(self):
        try:
            _write_json(self.path, self.data)
        except OSError:
            pass
