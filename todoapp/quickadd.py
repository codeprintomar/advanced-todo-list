"""Quick add: read a date, a time, a repeat, a category or a star out of the
sentence someone typed, the way the phone app does.

The point is that "call the printer tomorrow at 5pm #work" becomes a task with a
due date, a reminder and a category without touching another control. Whatever
cannot be read stays in the title, and the title is never emptied.

Arabic is read in the same pass, because the app is one language at a time but
the person typing may use either.
"""
import datetime
import re

WEEKDAYS_EN = {
    "monday": 0, "mon": 0, "tuesday": 1, "tue": 1, "wednesday": 2, "wed": 2,
    "thursday": 3, "thu": 3, "friday": 4, "fri": 4, "saturday": 5, "sat": 5,
    "sunday": 6, "sun": 6,
}

WEEKDAYS_AR = {
    "الاثنين": 0, "الإثنين": 0, "الثلاثاء": 1, "الأربعاء": 2, "الاربعاء": 2,
    "الخميس": 3, "الجمعة": 4, "السبت": 5, "الأحد": 6, "الاحد": 6,
}

REPEAT_WORDS = (
    (("every day", "daily", "كل يوم", "يوميا", "يومياً"), "day"),
    (("every week", "weekly", "كل أسبوع", "كل اسبوع", "أسبوعيا"), "week"),
    (("every month", "monthly", "كل شهر", "شهريا", "شهرياً"), "month"),
    (("every year", "yearly", "كل سنة", "سنويا", "سنوياً"), "year"),
)


def _take(pattern, text, flags=re.IGNORECASE):
    """Pull one match out of the text and return (match, shorter text)."""
    match = re.search(pattern, text, flags)
    if not match:
        return None, text
    text = (text[:match.start()] + " " + text[match.end():])
    return match, re.sub(r"\s+", " ", text).strip()


def _time_of_day(text):
    """Pull a time out of the text. Returns (minutes or None, shorter text)."""
    match, text = _take(r"\b(?:at\s+)?(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", text)
    if match:
        hour = int(match.group(1))
        minute = int(match.group(2) or 0)
        if match.group(3).lower() == "pm" and hour < 12:
            hour += 12
        if match.group(3).lower() == "am" and hour == 12:
            hour = 0
        if hour <= 23 and minute <= 59:
            return hour * 60 + minute, text
    match, text = _take(r"\b(?:at\s+)?(\d{1,2}):(\d{2})\b", text)
    if match:
        hour, minute = int(match.group(1)), int(match.group(2))
        if hour <= 23 and minute <= 59:
            return hour * 60 + minute, text
    match, text = _take(r"\b(?:at\s+)?(\d{1,2})\s*o'?clock\b", text)
    if match:
        hour = int(match.group(1))
        if hour <= 23:
            return hour * 60, text
    for word, minutes in (("noon", 12 * 60), ("midnight", 0),
                          ("الظهر", 12 * 60), ("منتصف الليل", 0)):
        pattern = (r"\b(?:at\s+)?%s\b" % re.escape(word)) if word.isascii() \
            else re.escape(word)
        match, text = _take(pattern, text)
        if match:
            return minutes, text
    # "5 العصر" and friends: the hour is Arabic but the reading is the same
    match, text = _take(
        r"(\d{1,2})\s*(العصر|بعد الضهر|بعد الظهر|مساء|مساءً|المساء|الصبح|صباحا|صباحاً|ليلا)",
        text)
    if match:
        hour = int(match.group(1))
        if match.group(2) in ("العصر", "بعد الضهر", "بعد الظهر", "مساء", "مساءً",
                              "المساء") and hour < 12:
            hour += 12
        if hour <= 23:
            return hour * 60, text
    return None, text


def _date_of(text, today):
    """Pull a due date out of the text. Returns (date or None, shorter text)."""
    for words, offset in (
        (("today", "tonight", "النهاردة", "النهارده", "اليوم"), 0),
        (("tomorrow", "tmrw", "tmr", "بكرة", "بكره", "غدا", "غداً"), 1),
        (("day after tomorrow", "بعد بكرة", "بعد بكره"), 2),
        (("next week", "الأسبوع الجاي", "الاسبوع الجاي"), 7),
    ):
        for word in words:
            pattern = (r"\b%s\b" % re.escape(word)) if word.isascii() else re.escape(word)
            match, text = _take(pattern, text)
            if match:
                return today + datetime.timedelta(days=offset), text

    match, text = _take(r"\bin (\d{1,2}) days?\b", text)
    if match:
        return today + datetime.timedelta(days=int(match.group(1))), text

    match, text = _take(r"بعد (\d{1,2}) (?:يوم|أيام|ايام)", text)
    if match:
        return today + datetime.timedelta(days=int(match.group(1))), text

    match, text = _take(r"\b(\d{4})-(\d{2})-(\d{2})\b", text)
    if match:
        try:
            return datetime.date(int(match.group(1)), int(match.group(2)),
                                 int(match.group(3))), text
        except ValueError:
            pass

    match, text = _take(r"\b(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\b", text)
    if match:
        day, month = int(match.group(1)), int(match.group(2))
        year = int(match.group(3)) if match.group(3) else today.year
        if year < 100:
            year += 2000
        try:
            return datetime.date(year, month, day), text
        except ValueError:
            pass

    match, text = _take(
        r"\b(?:next\s+)?(monday|mon|tuesday|tue|wednesday|wed|thursday|thu|"
        r"friday|fri|saturday|sat|sunday|sun)\b", text)
    if match:
        target = WEEKDAYS_EN[match.group(1).lower()]
        return _next_weekday(today, target), text

    for word, target in WEEKDAYS_AR.items():
        match, text = _take(re.escape(word), text)
        if match:
            return _next_weekday(today, target), text

    return None, text


def _next_weekday(today, target):
    ahead = (target - today.weekday()) % 7
    return today + datetime.timedelta(days=ahead or 7)


def parse(text, today=None, categories=None, aliases=None):
    """Read a quick-add line.

    Returns a dict with title, due (date or None), time (minutes or None),
    repeat (dict or None), category (name or None) and star (bool).
    """
    today = today or datetime.date.today()
    original = (text or "").strip()
    rest = original
    repeat = None
    category = None
    star = False

    for words, frequency in REPEAT_WORDS:
        for word in words:
            pattern = (r"\b%s\b" % re.escape(word)) if word.isascii() else re.escape(word)
            match, rest = _take(pattern, rest)
            if match:
                repeat = {"freq": frequency, "interval": 1}
                break
        if repeat:
            break

    due, rest = _date_of(rest, today)
    minutes, rest = _time_of_day(rest)

    match, rest = _take(r"#([\w\u0600-\u06FF]+)", rest)
    tag = match.group(0) if match else None
    if match:
        wanted = match.group(1).lower()
        table = dict(aliases or {})
        for name in (categories or []):
            table.setdefault(name.lower(), name)
        if wanted in table:
            category = table[wanted]
        else:
            for alias, name in table.items():
                if alias.startswith(wanted):
                    category = name
                    break
    if tag and not category:
        # no category answers to it, so the tag stays part of the title
        rest = (rest + " " + tag).strip()

    match, rest = _take(r"!star\b", rest)
    if match:
        star = True

    title = re.sub(r"\s+", " ", rest).strip()
    if not title:
        title = original
    return {
        "title": title,
        "due": due,
        "time": minutes,
        "repeat": repeat,
        "category": category,
        "star": star,
    }
