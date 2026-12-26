"""Turn friendly phrases like 'tomorrow at 3 pm' into timestamps."""

import re
from datetime import datetime, timedelta

WEEKDAYS = {
    "mon": 0, "monday": 0, "tue": 1, "tues": 1, "tuesday": 1,
    "wed": 2, "wednesday": 2, "thu": 3, "thur": 3, "thurs": 3, "thursday": 3,
    "fri": 4, "friday": 4, "sat": 5, "saturday": 5, "sun": 6, "sunday": 6,
}
MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9, "oct": 10,
    "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}

_UNIT_MS = {"s": 1000, "sec": 1000, "second": 1000, "m": 60000, "min": 60000,
            "minute": 60000, "h": 3600000, "hr": 3600000, "hour": 3600000,
            "d": 86400000, "day": 86400000}


def _ms(dt):
    return int(dt.timestamp() * 1000)


def parse_when(raw, now=None):
    """Return milliseconds since epoch, or None if the phrase has no clear time."""
    if raw is None:
        return None
    text = re.sub(r"\s+", " ", str(raw).strip().lower())
    if not text:
        return None
    now = now or datetime.now()
    if isinstance(now, (int, float)):
        now = datetime.fromtimestamp(now / 1000.0)

    m = re.match(r"^in\s+(\d+(?:\.\d+)?)\s*(seconds?|secs?|s|minutes?|mins?|m|hours?|hrs?|h|days?|d)(?:\s+from now)?$", text)
    if m:
        n = float(m.group(1))
        unit = m.group(2)
        key = unit if unit in _UNIT_MS else unit.rstrip("s")
        amount = _UNIT_MS.get(key) or _UNIT_MS.get(key[:3]) or _UNIT_MS.get(key[:1])
        if amount:
            return int(now.timestamp() * 1000 + n * amount)

    iso = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})(?:[t ](\d{1,2}):(\d{2}))?", text)
    if iso:
        year, month, day = int(iso.group(1)), int(iso.group(2)), int(iso.group(3))
        hour = int(iso.group(4)) if iso.group(4) else None
        minute = int(iso.group(5)) if iso.group(5) else 0
        if hour is None:
            hour = 9
        try:
            return _ms(datetime(year, month, day, hour, minute))
        except ValueError:
            return None

    base = now.replace(hour=0, minute=0, second=0, microsecond=0)
    explicit_day = False

    if "tomorrow" in text:
        base += timedelta(days=1)
        explicit_day = True
    elif re.search(r"\b(today|tonight|this morning|this afternoon|this evening)\b", text):
        explicit_day = True
    else:
        wd = re.search(r"\b(sunday|monday|tuesday|wednesday|thursday|friday|saturday|sun|mon|tues?|wed|thurs?|fri|sat)\b", text)
        if wd:
            target = WEEKDAYS[wd.group(1)]
            diff = (target - base.weekday()) % 7
            if diff == 0:
                diff = 7
            base += timedelta(days=diff)
            explicit_day = True
        else:
            mon = re.search(r"\b(january|jan|february|feb|march|mar|april|apr|may|june|jun|july|jul|august|aug|september|sept|sep|october|oct|november|nov|december|dec)\s+(\d{1,2})(?:st|nd|rd|th)?\b", text)
            if mon:
                try:
                    base = base.replace(month=MONTHS[mon.group(1)], day=int(mon.group(2)))
                    if base.date() < now.date():
                        base = base.replace(year=base.year + 1)
                    explicit_day = True
                except ValueError:
                    return None
            else:
                dm = re.match(r"^(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?", text)
                if dm:
                    year = int(dm.group(3)) if dm.group(3) else now.year
                    if year < 100:
                        year += 2000
                    try:
                        base = datetime(year, int(dm.group(1)), int(dm.group(2)))
                        explicit_day = True
                    except ValueError:
                        return None

    hour = minute = None
    ampm = None
    tm = (re.search(r"\b(?:at|@)\s*(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\b", text)
          or re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", text))
    if tm:
        hour = int(tm.group(1))
        minute = int(tm.group(2) or 0)
        ampm = tm.group(3)
    elif "noon" in text:
        hour, minute = 12, 0
    elif "midnight" in text:
        hour, minute = 0, 0
        base += timedelta(days=1)

    if hour is None:
        if re.search(r"\b(morning)\b", text):
            hour = 9
        elif re.search(r"\b(afternoon)\b", text):
            hour = 14
        elif re.search(r"\b(evening|tonight)\b", text):
            hour = 19
        elif re.search(r"\bnight\b", text):
            hour = 21
        elif explicit_day:
            hour = 9
        else:
            return None

    if ampm:
        hour = hour % 12 + (12 if ampm == "pm" else 0)
    elif tm and hour >= 1 and hour <= 7 and "morning" not in text:
        hour += 12
    if hour > 23 or minute > 59 or hour < 0 or minute < 0:
        return None
    dt = base.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if not explicit_day and dt <= now:
        dt += timedelta(days=1)
    return _ms(dt)


def fmt_when(ms):
    try:
        dt = datetime.fromtimestamp(ms / 1000.0)
        hour = dt.hour % 12 or 12
        ampm = "AM" if dt.hour < 12 else "PM"
        return "%s, %s %d · %d:%02d %s" % (dt.strftime("%a"), dt.strftime("%b"), dt.day, hour, dt.minute, ampm)
    except (ValueError, OSError, TypeError):
        return str(ms)
