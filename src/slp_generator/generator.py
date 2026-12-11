"""Generation of German standard load profiles (SLP) according to BDEW.

This module implements :class:`SlpGenerator`, the main entry point of the
package. It combines the static quarter-hourly values of the BDEW profile
table with a German holiday calendar and the BDEW dynamisation function to
produce 15-minute load profile time series.
"""

import calendar
import datetime
from pathlib import Path

import polars as pl

from .constants import DayType, Profile, State
from .slp_calendar import SlpCalendar
from .slp_data import SlpData

_DYNAMISED_PROFILES = frozenset({Profile.H25, Profile.P25, Profile.S25})
"""Profiles that are scaled with the BDEW dynamisation polynomial in
:meth:`SlpGenerator.get`."""


class SlpGenerator:
    """Generates 15-minute standard load profile time series.

    The generator follows the BDEW methodology for synthetic standard load
    profiles (2025 edition):

    1. Every calendar day is classified as working day, Saturday or
       Sunday/public holiday, taking state-specific German public holidays
       into account.
    2. The static quarter-hourly profile values for the month and day type
       are taken from the profile table. All table values are normalised
       to an annual energy consumption of 1,000,000 kWh.
    3. The household profiles (``H25``, ``P25``, ``S25``) are scaled with
       the BDEW dynamisation polynomial to reflect seasonal variation.
    4. The result is scaled from 1,000,000 kWh/a to the requested annual
       energy consumption.
    """

    def __init__(self, profile_table_path: str | Path | None = None):
        """Initialises the generator.

        Args:
            profile_table_path: Path to the BDEW profile table (Excel, sheet
                0, layout as published by BDEW). If ``None``, the table
                bundled with the package (2025 edition,
                ``slp_generator/data/BDEW_SLP.xlsx``) is used.

        Raises:
            FileNotFoundError: If ``profile_table_path`` is given but does
                not exist.
        """
        self._data = SlpData(profile_table_path)
        self._calendar = SlpCalendar()

    def get(
        self,
        start: datetime.datetime,
        end: datetime.datetime,
        slp_id: Profile,
        state: State,
        annual_energy_consumption: float = 1.0,
    ) -> pl.DataFrame:
        """Generates the load profile time series for a date range.

        Both boundaries are inclusive: the result contains one row for every
        15-minute interval-end timestamp ``t`` with ``start <= t <= end``.
        Rows are sorted by ``time``.

        Args:
            start: First timestamp of the requested range (inclusive).
            end: Last timestamp of the requested range (inclusive); must be
                after ``start``.
            slp_id: The load profile to generate, e.g. ``Profile.H25``.
            state: German federal state in which the customer is located.
                Determines which state-specific public holidays apply; use
                ``State.GLOBAL`` for nationwide holidays only.
            annual_energy_consumption: Annual energy consumption of the
                customer in kWh/a. The profile is scaled from the table's
                normalisation of 1,000,000 kWh/a to this value. Defaults to
                ``1.0``, i.e. a normalised profile.

        Returns:
            A ``polars`` DataFrame with one row per 15-minute interval,
            sorted by ``time``, with the columns:

            * ``time``: Timestamp of the end of the 15-minute interval.
            * ``month``: Calendar month of the day (1-12).
            * ``day_type``: Day type code of the day (``"wt"``, ``"sa"`` or
              ``"ft"``; see
              :class:`~slp_generator.constants.DayType`).
            * ``normalized_static_energy``: Static table value in kWh per
              15-minute interval, normalised to 1,000,000 kWh/a.
            * ``day_of_year``: Ordinal day of the year (1-366).
            * ``dynamic_factor``: BDEW dynamisation factor (only present
              for ``H25``, ``P25`` and ``S25``).
            * ``normalized_energy``: Energy after dynamisation in kWh per
              15-minute interval, normalised to 1,000,000 kWh/a.
            * ``energy``: Energy in kWh consumed in the 15-minute interval
              ending at ``time``, scaled to ``annual_energy_consumption``.
            * ``power``: Average power in kW over the 15-minute interval
              (``energy / 0.25 h``).

            Summing ``energy`` over a full year therefore yields
            approximately ``annual_energy_consumption`` (deviations below
            0.5 % stem from the rounding of the published table values).

        Raises:
            ValueError: If ``end`` is not after ``start``.

        Example:
            >>> import datetime
            >>> from slp_generator import Profile, SlpGenerator, State
            >>> gen = SlpGenerator()
            >>> df = gen.get(
            ...     start=datetime.datetime(2025, 1, 1),
            ...     end=datetime.datetime(2025, 1, 1, 23, 45),
            ...     slp_id=Profile.H25,
            ...     state=State.BY,
            ...     annual_energy_consumption=5000.0,
            ... )
        """
        if start >= end:
            raise ValueError(f'The end date {end} must be after the start date {start}')
            
        if annual_energy_consumption <= 0:
            raise ValueError('The annual consumption needs to be greater than 0')

        first, last = start.date(), end.date()
        days = [first + datetime.timedelta(days=i) for i in range((last - first).days + 1)]
        df_days = pl.DataFrame({"time": days})


        df_days = df_days.with_columns(
            pl.col("time")
            .map_elements(
                lambda x: self._calendar.get_day_type(x, state=state).value,
                return_dtype=pl.String,
            )
            .alias("day_type")
        ).with_columns(pl.col("time").dt.month().alias("month"))

        df = self._add_profiles_to_days(df_days, slp_id)

        # add day of year
        df = df.with_columns(pl.col("time").dt.ordinal_day().alias("day_of_year"))

        # dynamisation
        if slp_id in _DYNAMISED_PROFILES:
            df = self._apply_dynamisation_function(df)
        else:
            df = df.with_columns(
                pl.col("normalized_static_energy").alias("normalized_energy")
            )

        # denormalize
        df = df.with_columns(
            (
                pl.col("normalized_energy")
                * self._scaling_factor(annual_energy_consumption)
            ).alias("energy")
        )

        # average power over the 15-minute interval
        df = df.with_columns((pl.col("energy") / 0.25).alias("power"))

        df = df.sort("time")

        return df.filter(pl.col("time").is_between(start, end))

    def _add_profiles_to_days(
        self, df_days: pl.DataFrame, slp_id: Profile
    ) -> pl.DataFrame:
        """Concatenates the static profile values of every day in ``df_days``.

        Args:
            df_days: DataFrame with the columns ``time`` (a date), ``day_type``
                and ``month``.
            slp_id: The load profile whose values are looked up.

        Returns:
            A DataFrame with the quarter-hourly rows of all days, with the
            columns ``time`` (full timestamp), ``month``, ``day_type`` and
            ``normalized_static_energy``.
        """
        df = None

        for day, day_type, month in df_days.iter_rows():
            df_day_data = self._data.get_day(
                profile=slp_id, month=calendar.Month(month), day_type=DayType(day_type)
            )
            df_day_data = df_day_data.with_columns(
                pl.col("time").map_elements(
                    lambda t: datetime.datetime.combine(day, t)
                )
            )
            if df is None:
                df = df_day_data
            else:
                df = pl.concat([df, df_day_data])
        return df

    def _apply_dynamisation_function(self, df: pl.DataFrame) -> pl.DataFrame:
        """Applies the BDEW dynamisation polynomial to ``normalized_static_energy``.

        The fourth-order polynomial is evaluated at the ordinal day of the
        year ``d``::

            F(d) = -3.92e-10*d**4 + 3.2e-7*d**3 - 7.02e-5*d**2
                   + 2.1e-3*d + 1.24

        It models the seasonal variation of household consumption as defined
        in the BDEW methodology for standard load profiles (see
        https://www.bdew.de/energie/standardlastprofile-strom/). The factor is
        stored in the ``dynamic_factor`` column, the dynamised energy in the
        ``normalized_energy`` column.
        """
        df_tmp = df.with_columns(pl.col('day_of_year').cast(pl.Float64))
        df = df_tmp.with_columns(
            (
                (-3.92e-10 * (pl.col("day_of_year") ** 4))
                + (3.2e-7 * (pl.col("day_of_year") ** 3))
                - (7.02e-5 * (pl.col("day_of_year") ** 2))
                + (2.1e-3 * pl.col("day_of_year"))
                + 1.24
            ).alias("dynamic_factor")
        )
        df = df.with_columns(
            (pl.col("normalized_static_energy") * pl.col("dynamic_factor")).alias(
                "normalized_energy"
            )
        )
        return df

    def _scaling_factor(self, annual_energy_consumption: float) -> float:
        """Returns the scaling factor from the table's 1,000,000 kWh/a normalisation.

        Args:
            annual_energy_consumption: Annual energy consumption in kWh/a.

        Returns:
            ``annual_energy_consumption / 1e6``.
        """
        return annual_energy_consumption / 1e6
