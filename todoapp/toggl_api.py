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
PROJECTS_URL = API_ROOT + "/me/projects"
TIMEOUT = 20
CACHE_SECONDS = 300        # a pull younger than five minutes is reused
PROJECT_SECONDS = 21600    # project names are asked for at most every six hours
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
    data.setdefault("range", ["", ""])
    data.setdefault("projects", {})
    data.setdefault("projects_at", "")
    data.setdefault("blocked_until", "")
    data.setdefault("wait_minutes", FIRST_WAIT_MINUTES)
    if not isinstance(data["entries"], list):
        data["entries"] = []
    if not isinstance(data["projects"], dict):
        data["projects"] = {}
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


def fetch_projects(token):
    """id -> name, so a project card can say the project's real name.

    One read per pull, from the same /me allowance as the entries.
    """
    payload = _request(PROJECTS_URL, token)
    if not isinstance(payload, list):
        return {}
    names = {}
    for item in payload:
        if isinstance(item, dict) and item.get("id") is not None:
            names[str(item["id"])] = str(item.get("name") or "").strip()
    return names


def refresh(force=False, now=None, days=30, start_date=None, end_date=None):
    """Pull the entries for a range, unless the cache already holds that range."""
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

    start = start_date or (now.date() - datetime.timedelta(days=days)).isoformat()
    end = end_date or now.date().isoformat()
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

    # Project names are only worth a second request when there is something
    # to name, and only now and then: the free plan allows 30 requests an hour.
    projects = dict(cache.get("projects") or {})
    projects_at = str(cache.get("projects_at") or "")
    asked_at = _stamp(projects_at)
    stale = (not asked_at) or (now - asked_at).total_seconds() > PROJECT_SECONDS
    if entries and (not projects or stale):
        try:
            projects = fetch_projects(token)
            projects_at = now.isoformat(timespec="seconds")
        except TogglError as error:
            if error.kind == "auth":
                raise
            projects = dict(cache.get("projects") or {})

    fresh = {
        "fetched_at": now.isoformat(timespec="seconds"),
        "entries": entries,
        "projects": projects,
        "projects_at": projects_at,
        "range": [start, end],
        "blocked_until": "",
        "wait_minutes": FIRST_WAIT_MINUTES,
    }
    write_cache(fresh)
    return fresh


# ---- reports, worked out here -------------------------------------------
def _entry_start(entry):
    """The entry's own day in this machine's time zone.

    Toggl sends the start in UTC. Reading the first ten characters of that
    stamp put anything tracked after midnight in Cairo on the day before, which
    quietly moved hours out of "today".
    """
    raw = str(entry.get("start") or "")
    try:
        stamp = datetime.datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return raw[:10]
    if stamp.tzinfo is not None:
        stamp = stamp.astimezone()
    return stamp.date().isoformat()


def in_range(entry, start=None, end=None):
    day = _entry_start(entry)
    if start and day < start:
        return False
    if end and day > end:
        return False
    return True


def filter_entries(entries, start=None, end=None):
    return [entry for entry in (entries or []) if in_range(entry, start, end)]


def covers(cache, start, end):
    """Does the cache already hold this whole range?"""
    held = cache.get("range") or ["", ""]
    try:
        held_start, held_end = str(held[0]), str(held[1])
    except (IndexError, TypeError):
        return False
    if not held_start or not held_end:
        return False
    return held_start <= str(start) and held_end >= str(end)


def _entry_hour(entry):
    stamp = str(entry.get("start") or "")
    try:
        return datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00")).hour
    except ValueError:
        return None


def summarise(entries, today=None, week_start=None, project_names=None):
    """Totals, leaders and patterns, from the entries we already hold."""
    today = today or datetime.date.today()
    week_start = week_start or (today - datetime.timedelta(days=today.weekday()))
    project_names = project_names or {}
    total = 0
    today_seconds = 0
    week_seconds = 0
    counted = 0
    by_day = {}
    by_task = {}
    by_project = {}
    by_hour = {}
    by_weekday = {}
    weekend_seconds = 0
    longest = 0
    for entry in entries or []:
        seconds = int(entry.get("duration") or 0)
        if seconds <= 0:      # a running entry reports a negative duration
            continue
        counted += 1
        day = _entry_start(entry)
        total += seconds
        longest = max(longest, seconds)
        by_day[day] = by_day.get(day, 0) + seconds
        if day == today.isoformat():
            today_seconds += seconds
        try:
            parsed_day = datetime.date.fromisoformat(day)
            if parsed_day >= week_start:
                week_seconds += seconds
            by_weekday[parsed_day.weekday()] = by_weekday.get(parsed_day.weekday(), 0) + seconds
            if parsed_day.weekday() >= 5:
                weekend_seconds += seconds
        except ValueError:
            pass
        label = (entry.get("description") or "").strip()
        by_task[label] = by_task.get(label, 0) + seconds
        project_id = entry.get("project_id")
        if project_id not in (None, "", 0):
            name = project_names.get(project_id) or project_names.get(str(project_id))
            by_project[name or "Project %s" % project_id] = \
                by_project.get(name or "Project %s" % project_id, 0) + seconds
        hour = _entry_hour(entry)
        if hour is not None:
            by_hour[hour] = by_hour.get(hour, 0) + seconds
    days = sorted(by_day.items(), reverse=True)
    return {
        "count": counted,
        "total": total,
        "today": today_seconds,
        "week": week_seconds,
        "by_day": days,
        "by_task": sorted(by_task.items(), key=lambda pair: -pair[1]),
        "by_project": sorted(by_project.items(), key=lambda pair: -pair[1]),
        "by_hour": sorted(by_hour.items()),
        "by_weekday": sorted(by_weekday.items()),
        "busiest_day": days[0] if days else ("", 0),
        "active_days": len(days),
        "average_session": int(total / counted) if counted else 0,
        "longest_session": longest,
        "weekend_seconds": weekend_seconds,
        "top_task": sorted(by_task.items(), key=lambda pair: -pair[1])[:1],
        "top_project": sorted(by_project.items(), key=lambda pair: -pair[1])[:1],
        "busiest_hour": max(by_hour.items(), key=lambda pair: pair[1]) if by_hour else None,
    }


def to_csv(entries, project_names=None):
    """Every entry as a row, for a spreadsheet or an accountant."""
    import csv
    import io

    project_names = project_names or {}
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["Start date", "Start", "End", "Duration", "Seconds",
                     "Project", "Description", "Tags", "Billable"])
    for entry in sorted(entries or [], key=lambda e: str(e.get("start") or "")):
        seconds = int(entry.get("duration") or 0)
        if seconds <= 0:
            continue
        project_id = entry.get("project_id")
        project = project_names.get(project_id) or project_names.get(str(project_id)) or ""
        if not project and project_id not in (None, "", 0):
            project = "Project %s" % project_id
        start = str(entry.get("start") or "")
        stop = str(entry.get("stop") or "")
        tags = entry.get("tags") or []
        writer.writerow([
            start[:10],
            start[11:16],
            stop[11:16],
            humanise(seconds),
            seconds,
            project,
            (entry.get("description") or "").strip(),
            ", ".join(str(tag) for tag in tags),
            "yes" if entry.get("billable") else "",
        ])
    return buffer.getvalue()


def humanise(seconds, hours_pattern="{h}h {m}m", minutes_pattern="{m}m"):
    seconds = int(seconds or 0)
    whole_hours, rest = divmod(seconds, 3600)
    mins = rest // 60
    if whole_hours:
        return hours_pattern.format(h=whole_hours, m="%02d" % mins)
    return minutes_pattern.format(m=mins)
