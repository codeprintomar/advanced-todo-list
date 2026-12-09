"""Reading time entries from Toggl Track, and nothing else.

Only the /me/time_entries endpoint is used. Every report is worked out here, on
this machine, so the app never spends the account's small monthly allowance for
report data. Toggl's free plan allows 30 requests an hour on /me endpoints and
answers HTTP 402 when that is used up, which is a limit, not a bad password.
"""
import base64
import datetime
import json
import os
import urllib.error
import urllib.parse
import urllib.request

from . import config

API_ROOT = "https://api.track.toggl.com/api/v9"
TIMEOUT = 20
CACHE_SECONDS = 300        # a pull younger than five minutes is reused
FIRST_WAIT_MINUTES = 15    # after a 402, wait before asking again
MAX_WAIT_MINUTES = 60


class TogglError(Exception):
    """Something Toggl said, in a shape the interface can explain."""

    def __init__(self, kind, detail="", blocked_minutes=0):
        super().__init__(detail or kind)
        self.kind = kind            # no_token | auth | rate | network | server
        self.detail = detail
        self.blocked_minutes = int(blocked_minutes or 0)


# ---- the token, in its own file ------------------------------------------
def token_path():
    return config.data_file("toggl_token.txt")


def save_token(token):
    token = (token or "").strip()
    path = token_path()
    if not token:
        clear_token()
        return ""
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(token)
    try:  # only this account should be able to read it
        os.chmod(path, 0o600)
    except OSError:
        pass
    return path


def load_token():
    path = token_path()
    if not os.path.exists(path):
        return ""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return handle.read().strip()
    except OSError:
        return ""


def has_token():
    return bool(load_token())


def clear_token():
    path = token_path()
    if os.path.exists(path):
        try:
            os.remove(path)
        except OSError:
            pass


# ---- the cache -----------------------------------------------------------
def cache_path():
    return config.data_file("toggl_cache.json")


def read_cache():
    path = cache_path()
    if not os.path.exists(path):
        return {"fetched_at": "", "entries": [], "blocked_until": "",
                "wait_minutes": FIRST_WAIT_MINUTES}
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    data.setdefault("fetched_at", "")
    data.setdefault("entries", [])
    data.setdefault("blocked_until", "")
    data.setdefault("wait_minutes", FIRST_WAIT_MINUTES)
    if not isinstance(data["entries"], list):
        data["entries"] = []
    return data


def write_cache(data):
    try:
        with open(cache_path(), "w", encoding="utf-8") as handle:
            json.dump(data, handle)
    except OSError:
        pass


# ---- talking to Toggl ----------------------------------------------------
def _stamp(value):
    try:
        return datetime.datetime.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None


def _request(url, token):
    """One GET, with the token in the basic-auth slot Toggl expects."""
    raw = ("%s:api_token" % token).encode("utf-8")
    request = urllib.request.Request(url)
    request.add_header("Authorization", "Basic " + base64.b64encode(raw).decode("ascii"))
    request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            body = response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        code = getattr(error, "code", 0)
        if code in (401, 403):
            raise TogglError("auth", "HTTP %s" % code)
        if code == 402:
            raise TogglError("rate", "HTTP 402")
        if code == 429:
            raise TogglError("rate", "HTTP 429")
        raise TogglError("server", "HTTP %s" % code)
    except urllib.error.URLError as error:
        raise TogglError("network", str(getattr(error, "reason", error)))
    except OSError as error:
        raise TogglError("network", str(error))
    try:
        return json.loads(body)
    except ValueError:
        raise TogglError("server", "unreadable answer")


def fetch_entries(token, start_date, end_date):
    """The raw time entries between two YYYY-MM-DD days."""
    query = urllib.parse.urlencode({"start_date": start_date, "end_date": end_date})
    url = "%s/me/time_entries?%s" % (API_ROOT, query)
    payload = _request(url, token)
    if isinstance(payload, dict):     # Toggl reports its own errors as an object
        message = payload.get("message") or payload.get("error") or ""
        raise TogglError("server", str(message)[:200])
    if not isinstance(payload, list):
        raise TogglError("server", "unexpected answer")
    return [item for item in payload if isinstance(item, dict)]


def refresh(force=False, now=None, days=30):
    """Pull the last month of entries, unless the cache is still fresh."""
    now = now or datetime.datetime.now()
    token = load_token()
    if not token:
        raise TogglError("no_token")
    cache = read_cache()

    blocked_until = _stamp(cache.get("blocked_until"))
    if blocked_until and blocked_until > now:
        minutes = max(1, int((blocked_until - now).total_seconds() // 60) + 1)
        raise TogglError("rate", "waiting", blocked_minutes=minutes)

    fetched_at = _stamp(cache.get("fetched_at"))
    if fetched_at and not force:
        if (now - fetched_at).total_seconds() < CACHE_SECONDS:
            return cache

    start = (now.date() - datetime.timedelta(days=days)).isoformat()
    end = now.date().isoformat()
    try:
        entries = fetch_entries(token, start, end)
    except TogglError as error:
        if error.kind == "rate":
            wait = int(cache.get("wait_minutes") or FIRST_WAIT_MINUTES)
            error.blocked_minutes = wait
            cache["blocked_until"] = (now + datetime.timedelta(
                minutes=wait)).isoformat(timespec="seconds")
            cache["wait_minutes"] = min(MAX_WAIT_MINUTES, wait * 2)
            write_cache(cache)
        raise

    fresh = {
        "fetched_at": now.isoformat(timespec="seconds"),
        "entries": entries,
        "blocked_until": "",
        "wait_minutes": FIRST_WAIT_MINUTES,
    }
    write_cache(fresh)
    return fresh


# ---- reports, worked out here -------------------------------------------
def _entry_start(entry):
    return str(entry.get("start") or "")[:10]


def summarise(entries, today=None, week_start=None):
    """Totals by day and by task, from the entries we already hold."""
    today = today or datetime.date.today()
    week_start = week_start or (today - datetime.timedelta(days=today.weekday()))
    total = 0
    today_seconds = 0
    week_seconds = 0
    by_day = {}
    by_task = {}
    for entry in entries or []:
        seconds = int(entry.get("duration") or 0)
        if seconds <= 0:      # a running entry reports a negative duration
            continue
        day = _entry_start(entry)
        total += seconds
        by_day[day] = by_day.get(day, 0) + seconds
        if day == today.isoformat():
            today_seconds += seconds
        try:
            if datetime.date.fromisoformat(day) >= week_start:
                week_seconds += seconds
        except ValueError:
            pass
        label = (entry.get("description") or "").strip()
        by_task[label] = by_task.get(label, 0) + seconds
    return {
        "count": len([e for e in (entries or []) if int(e.get("duration") or 0) > 0]),
        "total": total,
        "today": today_seconds,
        "week": week_seconds,
        "by_day": sorted(by_day.items(), reverse=True),
        "by_task": sorted(by_task.items(), key=lambda pair: -pair[1]),
    }


def humanise(seconds, hours_pattern="{h}h {m}m", minutes_pattern="{m}m"):
    seconds = int(seconds or 0)
    whole_hours, rest = divmod(seconds, 3600)
    mins = rest // 60
    if whole_hours:
        return hours_pattern.format(h=whole_hours, m="%02d" % mins)
    return minutes_pattern.format(m=mins)
