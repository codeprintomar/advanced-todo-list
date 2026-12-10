"""Reading the phone's task list, and nothing else.

Todoery is one JSON document on a Cloudflare Worker: tasks, categories,
delete tombstones, settings and a revision number. This module only reads it.
There is no write path here on purpose: the first linked build must not be able
to change anything on the phone.
"""
import datetime
import json
import os
import urllib.error
import urllib.request

from . import config, sync_key

BASE_DEFAULT = "https://todoery.jarvis-c6dff1.workers.dev"
TIMEOUT = 20
CACHE_NAME = "phone_cache.json"
MAX_TASKS = 5000


class SyncError(Exception):
    """Something the phone list said, in a shape the page can explain."""

    def __init__(self, kind, detail=""):
        super().__init__(detail or kind)
        self.kind = kind            # no_key | auth | network | server | bad_data
        self.detail = detail


def cache_path():
    return config.data_file(CACHE_NAME)


# ---- talking to the worker -----------------------------------------------
def _get(url, key):
    request = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + key,
        "Accept": "application/json",
        "User-Agent": "AdvancedTodoList",
    })
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return json.loads(response.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as error:
        if error.code in (401, 403):
            raise SyncError("auth", "HTTP %d" % error.code)
        raise SyncError("server", "HTTP %d" % error.code)
    except urllib.error.URLError as error:
        raise SyncError("network", str(getattr(error, "reason", error)))
    except ValueError as error:
        raise SyncError("bad_data", str(error))


def fetch_state(key=None, base=None):
    """The whole document: tasks, cats, deleted, settings, rev."""
    key = sync_key.load_key() if key is None else key
    if not key:
        raise SyncError("no_key")
    data = _get((base or BASE_DEFAULT).rstrip("/") + "/api/todo/state", key)
    if not isinstance(data, dict) or not isinstance(data.get("tasks"), list):
        raise SyncError("bad_data", "the document has no task list")
    return data


def fetch_health(key=None, base=None):
    key = sync_key.load_key() if key is None else key
    if not key:
        raise SyncError("no_key")
    data = _get((base or BASE_DEFAULT).rstrip("/") + "/api/todo/health", key)
    if not isinstance(data, dict):
        raise SyncError("bad_data", "health is not an object")
    return data


def host(base=None):
    """The worker's address without its scheme, for a short status line."""
    text = (base or BASE_DEFAULT).rstrip("/")
    for prefix in ("https://", "http://"):
        if text.startswith(prefix):
            text = text[len(prefix):]
    return text


# ---- the last copy, so the page opens with something ----------------------
def _trim(task):
    if not isinstance(task, dict):
        return None
    keys = ("id", "title", "notes", "cat", "due", "time", "done", "doneAt",
            "star", "pri", "repeat", "subs", "created", "updated", "order")
    trimmed = {key: task.get(key) for key in keys if key in task}
    subs = trimmed.get("subs")
    if isinstance(subs, list):
        trimmed["subs"] = [{"id": item.get("id"), "title": item.get("title"),
                            "done": bool(item.get("done"))}
                           for item in subs if isinstance(item, dict)][:200]
    return trimmed


def write_cache(state, now=None):
    """Keep what the page shows. Small on purpose: no settings, no tombstones."""
    tasks = []
    for task in state.get("tasks") or []:
        trimmed = _trim(task)
        if trimmed is not None:
            tasks.append(trimmed)
        if len(tasks) >= MAX_TASKS:
            break
    cats = []
    for item in state.get("cats") or []:
        if isinstance(item, dict) and item.get("id"):
            cats.append({"id": item.get("id"), "name": item.get("name"),
                         "color": item.get("color"), "order": item.get("order")})
    deleted = [str(value) for value in (state.get("deleted") or [])][-MAX_TASKS:]
    payload = {
        "fetched_at": (now or datetime.datetime.now()).isoformat(timespec="seconds"),
        "rev": state.get("rev"),
        "updated_at": state.get("updatedAt"),
        "tasks": tasks,
        "cats": cats,
        "deleted": deleted,
    }
    config.data_dir()
    temp = config.data_file(".phone_cache.tmp")
    with open(temp, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
    os.replace(temp, cache_path())
    return payload


def read_cache():
    try:
        with open(cache_path(), "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def clear_cache():
    try:
        os.unlink(cache_path())
    except OSError:
        pass
