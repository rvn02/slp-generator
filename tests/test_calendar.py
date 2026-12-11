"""Unit tests for the day-type classification of :class:`SlpCalendar`."""

import datetime

import pytest

from slp_generator import DayType, State
from slp_generator.slp_calendar import SlpCalendar


@pytest.fixture(scope="module")
def cal() -> SlpCalendar:
    return SlpCalendar()


def test_working_day(cal):
    # 2025-01-08 is a Wednesday without a public holiday
    assert cal.get_day_type(datetime.date(2025, 1, 8), State.BY) is DayType.WT


def test_saturday(cal):
    assert cal.get_day_type(datetime.date(2025, 1, 4), State.BY) is DayType.SA


def test_sunday(cal):
    assert cal.get_day_type(datetime.date(2025, 1, 5), State.BY) is DayType.FT


def test_holiday_on_weekday_is_ft(cal):
    # 2025-01-01 (New Year) is a Wednesday
    assert cal.get_day_type(datetime.date(2025, 1, 1), State.GLOBAL) is DayType.FT


def test_nationwide_holiday_in_global(cal):
    # 2025-10-03 (Day of German Unity) is a Friday and a nationwide holiday
    assert cal.get_day_type(datetime.date(2025, 10, 3), State.GLOBAL) is DayType.FT


def test_state_specific_holiday(cal):
    # 2025-01-06 (Epiphany) is a Monday: holiday in Bavaria, not in Berlin
    assert cal.get_day_type(datetime.date(2025, 1, 6), State.BY) is DayType.FT
    assert cal.get_day_type(datetime.date(2025, 1, 6), State.BE) is DayType.WT


def test_accepts_date_and_datetime(cal):
    # The generator passes ``datetime.date`` values; the calendar must
    # classify both ``date`` and ``datetime`` identically.
    assert (
        cal.get_day_type(datetime.date(2025, 1, 8), State.BY)
        == cal.get_day_type(datetime.datetime(2025, 1, 8, 14, 30), State.BY)
    )
