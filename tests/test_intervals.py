"""Tests for the interval arithmetic and boundary behaviour of ``get``."""

import datetime

from slp_generator import Profile, State


def test_single_day_has_96_quarter_hours(gen):
    df = gen.get(
        start=datetime.datetime(2025, 1, 1),
        end=datetime.datetime(2025, 1, 1, 23, 45),
        slp_id=Profile.H25,
        state=State.BY,
    )
    assert df.height == 96
    assert df["time"][0] == datetime.datetime(2025, 1, 1, 0, 0)
    assert df["time"][-1] == datetime.datetime(2025, 1, 1, 23, 45)


def test_non_midnight_boundaries(gen):
    # Regression test: a day-range built from timestamps with a time of
    # day used to drop the last calendar day entirely (48 instead of 97
    # rows). Expected: 48 intervals on Jan 1 (12:00-23:45) plus 49 on
    # Jan 2 (00:00-12:00), both boundaries inclusive.
    df = gen.get(
        start=datetime.datetime(2025, 1, 1, 12, 0),
        end=datetime.datetime(2025, 1, 2, 12, 0),
        slp_id=Profile.H25,
        state=State.BY,
    )
    assert df.height == 97
    assert df["time"][0] == datetime.datetime(2025, 1, 1, 12, 0)
    assert df["time"][-1] == datetime.datetime(2025, 1, 2, 12, 0)


def test_end_is_inclusive_at_midnight(gen):
    df = gen.get(
        start=datetime.datetime(2025, 1, 1),
        end=datetime.datetime(2025, 1, 2),
        slp_id=Profile.H25,
        state=State.BY,
    )
    # 96 intervals on Jan 1 plus the 00:00 interval-end on Jan 2
    assert df.height == 97
    assert df["time"][-1] == datetime.datetime(2025, 1, 2, 0, 0)


def test_sorted_without_duplicates(gen):
    df = gen.get(
        start=datetime.datetime(2025, 1, 1),
        end=datetime.datetime(2025, 3, 31, 23, 45),
        slp_id=Profile.H25,
        state=State.BY,
    )
    assert df["time"].is_sorted()
    assert df["time"].n_unique() == df.height
