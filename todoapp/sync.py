"""What a phone task means on this side.

The phone keeps tasks in one document with its own field names. This module
turns that document into plain rows the page can draw, in the language the
window is in, and adds up the counts the tiles show. Nothing here writes.
"""
import datetime


def _text(value):
    return "" if value is None else str(value)


def _date(value):
    """The phone stores due as "YYYY-MM-DD"; anything else is not a date."""
    text = _text(value)[:10]
    if not text:
        return None
    try:
        return datetime.date.fromisoformat(text)
    except ValueError:
        return None


def _stamp(value):
    """epoch milliseconds on the phone, a datetime here."""
    try:
        return datetime.datetime.fromtimestamp(int(value) / 1000.0)
    except (TypeError, ValueError, OSError, OverflowError):
        return None


def category_names(cats):
    names = {}
    for item in cats or []:
        if isinstance(item, dict) and item.get("id"):
            names[str(item["id"])] = _text(item.get("name")) or str(item["id"])
    return names


def steps(task):
    """How many embedded steps are done, out of how many."""
    subs = task.get("subs") or []
    total = 0
    done = 0
    for item in subs:
        if not isinstance(item, dict) or not _text(item.get("title")).strip():
            continue
        total += 1
        if item.get("done"):
            done += 1
    return done, total


def rows(cache):
    """The phone's tasks as plain dictionaries, tombstones already removed.

    Order: what is still open first, then by due date, then by the phone's own
    order, so the list reads the way the phone reads.
    """
    names = category_names(cache.get("cats") or [])
    dead = set(str(value) for value in (cache.get("deleted") or []))
    out = []
    for index, task in enumerate(cache.get("tasks") or []):
        if not isinstance(task, dict):
            continue
        task_id = _text(task.get("id"))
        if not task_id or task_id in dead:
            continue
        title = _text(task.get("title")).strip()
        if not title:
            continue
        done, total = steps(task)
        out.append({
            "id": task_id,
            "title": title,
            "notes": _text(task.get("notes")).strip(),
            "category": names.get(_text(task.get("cat")), ""),
            "due": _date(task.get("due")),
            "done": bool(task.get("done")),
            "star": bool(task.get("star")),
            "steps_done": done,
            "steps_total": total,
            "updated": _stamp(task.get("updated")),
            "order": task.get("order") if isinstance(task.get("order"), (int, float)) else index,
        })
    out.sort(key=lambda row: (row["done"],
                              row["due"] is None,
                              row["due"] or datetime.date.max,
                              row["order"]))
    return out


def summarise(items, today=None):
    today = today or datetime.date.today()
    done = sum(1 for row in items if row["done"])
    starred = sum(1 for row in items if row["star"])
    overdue = sum(1 for row in items
                  if not row["done"] and row["due"] is not None and row["due"] < today)
    return {"total": len(items), "done": done, "open": len(items) - done,
            "starred": starred, "overdue": overdue}


def grouped(items):
    """Rows under their category name, in the order the phone lists them."""
    order = []
    buckets = {}
    for row in items:
        name = row["category"] or ""
        if name not in buckets:
            buckets[name] = []
            order.append(name)
        buckets[name].append(row)
    return [(name, buckets[name]) for name in order]
