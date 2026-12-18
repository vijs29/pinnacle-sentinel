"""
Pinnacle Platform — trading-day calendar (INF-035).

This file is kept identical in pinnacle-infra (tools/audit), Quant, Veridia, Sentinel and the Hub (app/), apart from
the last function. If you change the rules in one place, change them in all five and their tests.

A trading day is a weekday on which the NYSE is open. Weekends and NYSE holidays are not trading
days, so they are never counted when a check asks "how old is this data?" or "is this outcome due?".

Standard library only, so it runs inside the pinnacle-ops container and on a laptop.

Holidays are computed from the exchange's rules, not typed in per year, so the calendar does not run
out. Closures that no rule predicts (days of national mourning, storms, the September 11 attacks) are
listed in EXTRA_CLOSURES. Early-close days (the day after Thanksgiving, Christmas Eve, July 3) are
trading days.
"""
from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache

# One-off closures. Add a line (with the reason) when the exchange closes for an unplanned reason.
EXTRA_CLOSURES = frozenset({
    date(2001, 9, 11), date(2001, 9, 12), date(2001, 9, 13), date(2001, 9, 14),  # September 11 attacks
    date(2004, 6, 11),                       # national day of mourning, Ronald Reagan
    date(2007, 1, 2),                        # national day of mourning, Gerald Ford
    date(2012, 10, 29), date(2012, 10, 30),  # Hurricane Sandy
    date(2018, 12, 5),                       # national day of mourning, George H. W. Bush
    date(2025, 1, 9),                        # national day of mourning, Jimmy Carter
})

_MONDAY, _THURSDAY, _SATURDAY, _SUNDAY = 0, 3, 5, 6


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    """The n-th given weekday of a month (n=1 is the first)."""
    first = date(year, month, 1)
    return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))


def _last_weekday(year: int, month: int, weekday: int) -> date:
    """The last given weekday of a month."""
    nxt = date(year + (month == 12), month % 12 + 1, 1)
    last = nxt - timedelta(days=1)
    return last - timedelta(days=(last.weekday() - weekday) % 7)


def _easter(year: int) -> date:
    """Western Easter Sunday (Meeus/Jones/Butcher algorithm)."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return date(year, month, day + 1)


def _observed(d: date) -> date:
    """A holiday on Saturday is observed on Friday, on Sunday on Monday."""
    if d.weekday() == _SATURDAY:
        return d - timedelta(days=1)
    if d.weekday() == _SUNDAY:
        return d + timedelta(days=1)
    return d


@lru_cache(maxsize=None)
def holidays(year: int) -> frozenset:
    """Weekdays in `year` on which the NYSE is closed."""
    days = set()
    new_year = date(year, 1, 1)
    if new_year.weekday() != _SATURDAY:       # a Saturday New Year's Day is NOT observed on the Friday before
        days.add(_observed(new_year))
    days.add(_nth_weekday(year, 1, _MONDAY, 3))              # Martin Luther King Jr. Day
    days.add(_nth_weekday(year, 2, _MONDAY, 3))              # Presidents' Day
    days.add(_easter(year) - timedelta(days=2))              # Good Friday
    days.add(_last_weekday(year, 5, _MONDAY))                # Memorial Day
    if year >= 2022:
        days.add(_observed(date(year, 6, 19)))               # Juneteenth
    days.add(_observed(date(year, 7, 4)))                    # Independence Day
    days.add(_nth_weekday(year, 9, _MONDAY, 1))              # Labor Day
    days.add(_nth_weekday(year, 11, _THURSDAY, 4))           # Thanksgiving
    days.add(_observed(date(year, 12, 25)))                  # Christmas
    days |= {d for d in EXTRA_CLOSURES if d.year == year}
    return frozenset(days)


def is_trading_day(d: date) -> bool:
    return d.weekday() < 5 and d not in holidays(d.year)


def last_trading_day(d: date) -> date:
    """The latest trading day on or before d."""
    while not is_trading_day(d):
        d -= timedelta(days=1)
    return d


def previous_trading_day(d: date) -> date:
    """The latest trading day strictly before d."""
    return last_trading_day(d - timedelta(days=1))


def shift_trading_days(d: date, n: int) -> date:
    """Move n trading days forward (n > 0) or back (n < 0). d itself may be a weekend or holiday."""
    step = 1 if n > 0 else -1
    left = abs(n)
    while left:
        d += timedelta(days=step)
        if is_trading_day(d):
            left -= 1
    return d


def trading_days_between(start: date, end: date) -> int:
    """Trading days after `start`, up to and including `end`. Friday to Monday is 1, not 3."""
    count = 0
    d = start + timedelta(days=1)
    while d <= end:
        if is_trading_day(d):
            count += 1
        d += timedelta(days=1)
    return count


def grading_due_cutoff(horizon_days: int, today: date) -> date:
    """Latest prediction date whose horizon_days-th trading day closed before today.

    A prediction made on date P is graded at the close of trading day P + horizon_days (the Quant grader
    runs at 4:35pm ET), so a prediction is overdue only when that day is before today. Predictions dated
    after the returned date are not due yet and must not be counted as stale.
    """
    return shift_trading_days(previous_trading_day(today), -horizon_days)


def trading_days_since_launch(launch: date, today: date) -> int:
    """Completed trading days from launch up to, but not including, today: the public "calibration day".

    Weekends and NYSE holidays are not counted. (Before INF-035 each product counted weekdays only, so the
    number included every market holiday.)
    """
    return trading_days_between(launch - timedelta(days=1), today - timedelta(days=1))
