"""Tests for the documented error behaviour."""

import datetime

import polars as pl
import pytest

from slp_generator import Profile, SlpGenerator, State


def test_end_before_start_raises(gen):
    with pytest.raises(ValueError, match="must be after the start date"):
        gen.get(
            start=datetime.datetime(2025, 1, 2),
            end=datetime.datetime(2025, 1, 1),
            slp_id=Profile.H25,
            state=State.BY,
        )


def test_end_equal_to_start_raises(gen):
    with pytest.raises(ValueError, match="must be after the start date"):
        gen.get(
            start=datetime.datetime(2025, 1, 1),
            end=datetime.datetime(2025, 1, 1),
            slp_id=Profile.H25,
            state=State.BY,
        )


@pytest.mark.parametrize("consumption", [0.0, -1000.0])
def test_non_positive_consumption_raises(gen, consumption):
    with pytest.raises(ValueError, match="greater than 0"):
        gen.get(
            start=datetime.datetime(2025, 1, 1),
            end=datetime.datetime(2025, 1, 2),
            slp_id=Profile.H25,
            state=State.BY,
            annual_energy_consumption=consumption,
        )


def test_missing_table_raises_with_download_hint():
    with pytest.raises(FileNotFoundError, match="bdew.de"):
        SlpGenerator(profile_table_path="/nonexistent/BDEW_SLP.xlsx")


def test_non_bdew_table_raises_missing_sheets(tmp_path):
    # A readable Excel file without profile sheets must fail with a clear
    # message at construction time, not with a ``KeyError`` at the first
    # ``get`` call.
    path = tmp_path / "not_a_bdew_table.xlsx"
    pl.DataFrame({"x": [1]}).write_excel(workbook=str(path))
    with pytest.raises(ValueError, match="missing sheets"):
        SlpGenerator(profile_table_path=path)
