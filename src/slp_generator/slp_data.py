"""Reading and parsing of the BDEW profile table (Excel format)."""

import calendar
from importlib.resources import files
from pathlib import Path

import polars as pl
import polars.selectors as cs

from .constants import DayType, Profile


class SlpData:
    """Provides access to the static quarter-hourly values of the BDEW table.

    The BDEW profile table contains, per profile, the quarter-hourly energy
    values for every combination of month and day type, normalised to an
    annual energy consumption of 1,000,000 kWh. The table is parsed once at
    construction; individual days are retrieved with :meth:`get_day`.
    """

    def __init__(self, bdew_table_path: str | Path | None = None):
        """Reads and parses the BDEW profile table.

        Args:
            bdew_table_path: Path to the BDEW profile table (Excel, sheet 0,
                layout as published by BDEW). If ``None``, the table bundled
                with the package (2025 edition,
                ``slp_generator/data/BDEW_SLP.xlsx``) is used.

        Raises:
            FileNotFoundError: If ``bdew_table_path`` is given but does not
                exist.
        """
        if bdew_table_path is None:
            bdew_table_path = files("slp_generator") / "data" / "BDEW_SLP.xlsx"
        try:
            raw_data = pl.read_excel(bdew_table_path, has_header=False, sheet_id = 0)
        except FileNotFoundError:
            raise FileNotFoundError(
                f"Profile table not found at {bdew_table_path}. "
                "Download it from https://www.bdew.de/energie/standardlastprofile-strom/."
            ) from None

        day_type_list = [d_t.value for d_t in DayType]
        profile_list = [p.value for p in Profile]

        columns = ['time']
        for month in range(1,13):
            for day_type in day_type_list:
                columns.append(str(month) + "_" + day_type)

        self._data : dict[str, pl.DataFrame] = {}

        for profile in raw_data:
            if profile not in profile_list:
                continue
            
            df = raw_data[profile]

            df_list = df['column_1'].to_list()[0:20]
            index = next(i for i, x in enumerate(df_list) if x == '[kWh]')
            
            df = (
                df
                .drop('column_0')
                [index+1:]
                .rename(lambda column_name: columns[int(column_name[-2:].replace("_", ""))-1])
                .with_columns(pl.col('time').str.extract(r"-(\d+:\d+)"))
                .with_columns(pl.col('time').str.to_time())
                .cast({pl.String: pl.Float32})
                )
            
            # unpivot:
            df = (
                    df
                    .unpivot(cs.matches('.*_'), index='time')
                    .with_columns(
                        pl.col('variable').str.split('_').list.get(0).alias('month'),
                        pl.col('variable').str.split('_').list.get(1).alias('day_type'),
                        pl.col('value').alias('normalized_static_energy'),
                    )
                    .with_columns(pl.col('month').str.to_integer())
                    .select('time', 'month', 'day_type', 'normalized_static_energy')
                )
            
            self._data[profile] = df

        missing = [p for p in profile_list if p not in self._data]
        if missing:
            raise ValueError(f"Profile table {bdew_table_path} is missing sheets for: {missing}")
    
            
        

    def get_day(self, profile: Profile, month: calendar.Month, day_type: DayType)->pl.DataFrame:
        """Returns the static profile values for one month and day type.

        Args:
            profile: The load profile to read, e.g. ``Profile.H25``.
            month: Calendar month (1-12).
            day_type: Day type of the values, e.g. ``DayType.WT``.

        Returns:
            A DataFrame with the columns ``time`` (end of the 15-minute
            interval) and ``normalized_static_energy`` (energy in kWh per
            15-minute interval, normalised to 1,000,000 kWh/a).
        """
        df = self._data[profile.value]
        df = (
            df
            .filter((pl.col('month') == month.value) & (pl.col('day_type') == day_type.value))
        )

        return df