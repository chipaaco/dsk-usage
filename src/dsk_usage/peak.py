from __future__ import annotations

import math
from datetime import date, datetime, time, timedelta, timezone

PEAK_WINDOWS = ((time(1, 0), time(4, 0)), (time(6, 0), time(10, 0)))

# Weekday Chinese public holidays from the State Council schedules.
# Weekends are always off-peak, so only Mon-Fri dates need to be listed.
HOLIDAYS = frozenset(
    {
        # 2026
        date(2026, 1, 1),
        date(2026, 1, 2),
        date(2026, 2, 16),
        date(2026, 2, 17),
        date(2026, 2, 18),
        date(2026, 2, 19),
        date(2026, 2, 20),
        date(2026, 2, 23),
        date(2026, 4, 6),
        date(2026, 5, 1),
        date(2026, 5, 4),
        date(2026, 5, 5),
        date(2026, 6, 19),
        date(2026, 9, 25),
        date(2026, 10, 1),
        date(2026, 10, 2),
        date(2026, 10, 5),
        date(2026, 10, 6),
        date(2026, 10, 7),
        # 2027
        date(2027, 1, 1),
        date(2027, 2, 5),
        date(2027, 2, 8),
        date(2027, 2, 9),
        date(2027, 2, 10),
        date(2027, 2, 11),
        date(2027, 2, 12),
        date(2027, 4, 5),
        date(2027, 5, 3),
        date(2027, 5, 4),
        date(2027, 5, 5),
        date(2027, 6, 9),
        date(2027, 9, 15),
        date(2027, 10, 1),
        date(2027, 10, 4),
        date(2027, 10, 5),
        date(2027, 10, 6),
        date(2027, 10, 7),
    }
)


def _is_peak_day(day: date) -> bool:
    return day.weekday() < 5 and day not in HOLIDAYS


def is_peak(now: datetime) -> bool:
    utc = now.astimezone(timezone.utc)
    if not _is_peak_day(utc.date()):
        return False
    current = utc.time()
    return any(start <= current < end for start, end in PEAK_WINDOWS)


def next_change(now: datetime) -> tuple[datetime, bool]:
    """Return the next peak/off-peak transition in UTC and the state after it."""
    utc = now.astimezone(timezone.utc)
    if is_peak(utc):
        end = time(4, 0) if utc.hour < 4 else time(10, 0)
        return datetime.combine(utc.date(), end, tzinfo=timezone.utc), False

    day = utc.date()
    for offset in range(400):
        candidate_day = day + timedelta(days=offset)
        if not _is_peak_day(candidate_day):
            continue
        for start in (time(1, 0), time(6, 0)):
            candidate = datetime.combine(candidate_day, start, tzinfo=timezone.utc)
            if candidate > utc:
                return candidate, True
    raise RuntimeError("no upcoming peak window found")


def format_duration(delta: timedelta) -> str:
    minutes = max(0, math.ceil(delta.total_seconds() / 60))
    hours, minutes = divmod(minutes, 60)
    if hours and minutes:
        return f"{hours}h {minutes}m"
    if hours:
        return f"{hours}h"
    return f"{minutes}m"


def offpeak_ranges(now: datetime) -> list[tuple[str, str]]:
    local = now if now.tzinfo is not None else now.astimezone()
    day_start = datetime.combine(local.date(), time(0), tzinfo=local.tzinfo)
    day_end = day_start + timedelta(days=1)
    ranges: list[tuple[datetime, datetime]] = []
    start: datetime | None = None
    cursor = day_start
    step = timedelta(minutes=1)
    while cursor < day_end:
        if not is_peak(cursor):
            if start is None:
                start = cursor
        elif start is not None:
            ranges.append((start, cursor))
            start = None
        cursor += step
    if start is not None:
        ranges.append((start, day_end))

    def label(moment: datetime, end: bool = False) -> str:
        if end and moment == day_end:
            return "24"
        if moment.minute == 0:
            return f"{moment.hour:02d}"
        return moment.strftime("%H:%M")

    return [(label(a), label(b, end=True)) for a, b in ranges]


def offpeak_line(now: datetime) -> str:
    ranges = offpeak_ranges(now)
    return "(" + "; ".join(f"{start}-{end}" for start, end in ranges) + ")"


def peak_line(now: datetime) -> str:
    utc = now.astimezone(timezone.utc)
    change, _ = next_change(utc)
    wait = format_duration(change - utc)
    windows = offpeak_line(now)
    if is_peak(utc):
        return f"peak, off-peak {windows} in {wait}"
    return f"off-peak {windows}, peak in {wait}"
