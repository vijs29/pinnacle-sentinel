"""Trading-day calendar and the public "calibration day" (INF-035).

The same file lives in Quant, Veridia, Sentinel and the Hub. It checks the calendar against NYSE closures typed in by hand
(not computed by the code under test), and guards the stats route against going back to counting weekdays only.
"""
from datetime import date, timedelta
from pathlib import Path

import pytest

from app import trading_days as td

# Published NYSE closures (month, day), typed in by hand.
CLOSED = {
    2021: [(1, 1), (1, 18), (2, 15), (4, 2), (5, 31), (7, 5), (9, 6), (11, 25), (12, 24)],
    2022: [(1, 17), (2, 21), (4, 15), (5, 30), (6, 20), (7, 4), (9, 5), (11, 24), (12, 26)],
    2025: [(1, 1), (1, 9), (1, 20), (2, 17), (4, 18), (5, 26), (6, 19), (7, 4), (9, 1), (11, 27), (12, 25)],
    2026: [(1, 1), (1, 19), (2, 16), (4, 3), (5, 25), (6, 19), (7, 3), (9, 7), (11, 26), (12, 25)],
    2027: [(1, 1), (1, 18), (2, 15), (3, 26), (5, 31), (6, 18), (7, 5), (9, 6), (11, 25), (12, 24)],
    2028: [(1, 17), (2, 21), (4, 14), (5, 29), (6, 19), (7, 4), (9, 4), (11, 23), (12, 25)],
}


def _closed(d):
    return d.weekday() >= 5 or (d.month, d.day) in CLOSED.get(d.year, [])


def _completed_days(launch, today):
    """Brute force: trading days from launch up to, not including, today."""
    d, n = launch, 0
    while d < today:
        if not _closed(d):
            n += 1
        d += timedelta(days=1)
    return n


@pytest.mark.parametrize("year", sorted(CLOSED))
def test_holidays_match_the_published_nyse_calendar(year):
    assert set(td.holidays(year)) == {date(year, m, d) for m, d in CLOSED[year]}


def test_a_saturday_new_year_is_not_observed_on_the_friday_before():
    assert td.is_trading_day(date(2021, 12, 31)) and td.is_trading_day(date(2027, 12, 31))


def test_weekends_and_holidays_are_not_trading_days():
    assert not td.is_trading_day(date(2026, 12, 12))      # Saturday
    assert not td.is_trading_day(date(2026, 12, 13))      # Sunday
    assert not td.is_trading_day(date(2026, 11, 26))      # Thanksgiving
    assert not td.is_trading_day(date(2026, 4, 3))        # Good Friday
    assert not td.is_trading_day(date(2026, 7, 3))        # July 4 is a Saturday: observed Friday


def test_early_close_days_and_other_federal_holidays_are_trading_days():
    assert td.is_trading_day(date(2026, 11, 27))
    assert td.is_trading_day(date(2026, 12, 24))
    assert td.is_trading_day(date(2026, 11, 11))
    assert td.is_trading_day(date(2026, 10, 12))


def test_juneteenth_is_a_holiday_from_2022_only():
    assert not td.is_trading_day(date(2022, 6, 20)) and td.is_trading_day(date(2021, 6, 18))


def test_one_off_closures_are_respected():
    assert not td.is_trading_day(date(2025, 1, 9)) and not td.is_trading_day(date(2001, 9, 12))


def test_friday_to_monday_is_one_trading_day_and_a_holiday_gap_is_one():
    assert td.trading_days_between(date(2026, 12, 11), date(2026, 12, 14)) == 1
    assert td.trading_days_between(date(2026, 11, 25), date(2026, 11, 27)) == 1


def test_trading_days_between_edges():
    assert td.trading_days_between(date(2026, 12, 11), date(2026, 12, 11)) == 0
    assert td.trading_days_between(date(2026, 12, 14), date(2026, 12, 11)) == 0
    assert td.trading_days_between(date(2026, 12, 11), date(2026, 12, 13)) == 0
    assert td.trading_days_between(date(2026, 12, 7), date(2026, 12, 14)) == 5


def test_last_and_previous_trading_day_and_shift():
    assert td.last_trading_day(date(2026, 12, 12)) == date(2026, 12, 11)
    assert td.last_trading_day(date(2026, 11, 26)) == date(2026, 11, 25)
    assert td.previous_trading_day(date(2026, 12, 14)) == date(2026, 12, 11)
    assert td.shift_trading_days(date(2026, 11, 25), 1) == date(2026, 11, 27)
    assert td.shift_trading_days(date(2026, 11, 27), -1) == date(2026, 11, 25)


# ── the public calibration day ────────────────────────────────────────────────
def test_calibration_day_skips_the_four_market_holidays_since_launch():
    launch, today = date(2026, 6, 18), date(2026, 12, 17)
    weekdays = sum(1 for i in range((today - launch).days) if (launch + timedelta(days=i)).weekday() < 5)
    assert weekdays == 130                                        # what the old weekday-only loop said
    assert td.trading_days_since_launch(launch, today) == 126     # June 19, July 3, Sept 7, Nov 26 are not counted


def test_calibration_day_counts_completed_days_only():
    launch = date(2026, 6, 18)
    assert td.trading_days_since_launch(launch, launch) == 0                      # launch day not finished yet
    assert td.trading_days_since_launch(launch, date(2026, 6, 19)) == 1           # launch day done
    assert td.trading_days_since_launch(launch, date(2026, 6, 22)) == 1           # June 19 holiday, weekend skipped: nothing new
    assert td.trading_days_since_launch(launch, date(2026, 6, 23)) == 2           # Monday 6-22 completed


def test_calibration_day_never_moves_on_weekends_or_holidays():
    launch = date(2026, 6, 18)
    assert td.trading_days_since_launch(launch, date(2026, 12, 13)) == td.trading_days_since_launch(launch, date(2026, 12, 12))
    thanksgiving = td.trading_days_since_launch(launch, date(2026, 11, 26))
    assert td.trading_days_since_launch(launch, date(2026, 11, 27)) == thanksgiving          # the holiday itself adds nothing
    assert td.trading_days_since_launch(launch, date(2026, 11, 28)) == thanksgiving + 1      # Friday 11-27 has completed


def test_calibration_day_matches_a_brute_force_count_on_every_day_for_half_a_year():
    launch = date(2026, 6, 18)
    d = launch
    while d < date(2027, 1, 20):
        assert td.trading_days_since_launch(launch, d) == _completed_days(launch, d), d
        d += timedelta(days=1)


def test_the_stats_route_uses_the_trading_day_counter_not_a_weekday_loop():
    main = Path(__file__).resolve().parents[1] / "app" / "api" / "main.py"
    source = main.read_text(encoding="utf-8")
    assert "from app.trading_days import trading_days_since_launch" in source
    assert "trading_days_since_launch(date(2026, 6, 18), date.today())" in source
    assert "def _trading_days" not in source
