"""Tests for the physical correctness of the generated profile values."""

import datetime

import pytest

from slp_generator import Profile, State
from slp_generator.generator import _DYNAMISED_PROFILES

FULL_YEAR = (
    datetime.datetime(2025, 1, 1),
    datetime.datetime(2025, 12, 31, 23, 45),
)


def test_full_year_sums_to_annual_consumption(gen):
    for profile in Profile:
        df = gen.get(*FULL_YEAR, profile, State.GLOBAL, 1e6)
        assert df.height == 35_040
        # Deviations stem from the rounding of the published table values
        assert df["energy"].sum() == pytest.approx(1e6, rel=0.01)
        assert df["energy"].min() > 0
        assert (df["power"] == df["energy"] / 0.25).all()


def test_scaling_is_linear(gen):
    june = (datetime.datetime(2025, 6, 1), datetime.datetime(2025, 6, 30, 23, 45))
    small = gen.get(*june, Profile.H25, State.BY, 1000.0)
    large = gen.get(*june, Profile.H25, State.BY, 2000.0)
    assert (small["energy"] * 2).round(9).equals(large["energy"].round(9))


def test_dynamisation_applies_only_to_household_profiles(gen):
    for profile in Profile:
        df = gen.get(
            datetime.datetime(2025, 1, 1),
            datetime.datetime(2025, 1, 1, 23, 45),
            profile,
            State.GLOBAL,
        )
        assert ("dynamic_factor" in df.columns) == (profile in _DYNAMISED_PROFILES)


def test_dynamic_factor_matches_bdew_formula(gen):
    df = gen.get(
        start=datetime.datetime(2025, 1, 1),
        end=datetime.datetime(2025, 1, 1, 23, 45),
        slp_id=Profile.H25,
        state=State.GLOBAL,
    )
    d = 1  # day of year
    expected = (
        -3.92e-10 * d**4 + 3.2e-7 * d**3 - 7.02e-5 * d**2 + 2.1e-3 * d + 1.24
    )
    assert df["dynamic_factor"][0] == pytest.approx(expected)
    assert df["normalized_energy"][0] == pytest.approx(
        df["normalized_static_energy"][0] * expected
    )
