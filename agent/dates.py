"""Date engine for the follow-up rules (followup_rules.md, rules 1-3 and 13).

All times are India time (IST, +05:30).
- Working days: Monday to Saturday. Sunday is off. No other holidays.
- Working hours: 10:00 <= time < 19:00. 19:00 itself is not sendable (PLAN.md, Q2).
- "N working days after" a message uses only its date: move forward N dates
  and skip every Sunday. The time of day does not matter.
"""

from datetime import date, datetime, time, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30), "IST")
WORK_START = time(10, 0)
WORK_END = time(19, 0)  # exclusive
SUNDAY = 6  # date.weekday()


def parse_ts(text: str) -> datetime:
    """Parse an ISO timestamp that must carry a UTC offset.

    Raises ValueError for impossible dates (e.g. 2026-02-32) or a missing offset.
    """
    if not isinstance(text, str):
        raise ValueError(f"timestamp is not a string: {text!r}")
    dt = datetime.fromisoformat(text)
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError(f"timestamp has no UTC offset: {text!r}")
    return dt.astimezone(IST)


def to_ist(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        raise ValueError(f"datetime has no timezone: {dt!r}")
    return dt.astimezone(IST)


def is_working_day(d: date) -> bool:
    return d.weekday() != SUNDAY


def add_working_days(d: date, n: int) -> date:
    """Rule 3: start from date d, move forward n dates, skip every Sunday."""
    if n < 0:
        raise ValueError(f"n must be >= 0, got {n}")
    if isinstance(d, datetime):
        d = to_ist(d).date()
    count = 0
    while count < n:
        d += timedelta(days=1)
        if is_working_day(d):
            count += 1
    return d


def next_working_day(d: date) -> date:
    return add_working_days(d, 1)


def is_sendable(dt: datetime) -> bool:
    """Rule 2: a working day and 10:00 <= time < 19:00 IST."""
    dt = to_ist(dt)
    return is_working_day(dt.date()) and WORK_START <= dt.time() < WORK_END


def next_sendable_date(dt: datetime) -> date:
    """The first date on or after dt on which a message can go out.

    If dt is sendable, that is dt's own date. Before 10:00 on a working day it is
    still the same date. After hours, or on a Sunday, it is the next working day.
    """
    dt = to_ist(dt)
    d = dt.date()
    if is_working_day(d) and dt.time() < WORK_END:
        return d
    return next_working_day(d)


def first_working_day_of_next_month(d: date) -> date:
    """Rule 13: the first working day of the month after the month of d."""
    if isinstance(d, datetime):
        d = to_ist(d).date()
    first = date(d.year + 1, 1, 1) if d.month == 12 else date(d.year, d.month + 1, 1)
    while not is_working_day(first):
        first += timedelta(days=1)
    return first
