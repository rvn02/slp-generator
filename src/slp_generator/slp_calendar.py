"""Classification of dates into BDEW day types via German public holidays."""

import datetime

import holidays

from .constants import DayType, State


class SlpCalendar:
    """Determines the BDEW day type of a date.

    Every date is classified as working day, Saturday or Sunday/public
    holiday. Public holidays are resolved per German federal state with the
    ``holidays`` package.
    """

    def __init__(self):
        """Precomputes the public holiday calendar for every state.

        One holiday calendar is created per
        :class:`~slp_generator.constants.State`; for ``State.GLOBAL`` only
        nationwide German public holidays are used.
        """
        self._de_holidays = {}
        for s in State:
            subdiv = s.name if s != State.GLOBAL else None
            
            self._de_holidays[s.name] = holidays.country_holidays(country="DE", subdiv=subdiv)

    def get_day_type(self, day: datetime.date | datetime.datetime, state: State)->DayType:
        """Determines the day type of a date for a federal state.

        Args:
            day: The date to classify; the time of day is ignored.
            state: Federal state whose public holidays apply.

        Returns:
            ``DayType.FT`` for Sundays and public holidays, ``DayType.WT``
            for Monday to Friday that is not a public holiday, and
            ``DayType.SA`` otherwise.
        """
        if self._is_public_holiday(day, state):
            return DayType.FT
        
        if self._is_sunday(day):
            return DayType.FT
        
        if self._is_working_day(day):
            return DayType.WT

        return DayType.SA

    @staticmethod
    def _as_date(day: datetime.date) -> datetime.date:
        """Returns the date part of ``day``, for both dates and datetimes."""
        return day.date() if isinstance(day, datetime.datetime) else day

    def _is_public_holiday(self, day: datetime.date, state: State)->bool:
        """Returns True if ``day`` is a public holiday in ``state``."""
        return self._as_date(day) in self._de_holidays[state.name]

    def _is_sunday(self, day: datetime.date)->bool:
        """Returns True if ``day`` is a Sunday."""
        return self._as_date(day).weekday() == 6

    def _is_working_day(self, day: datetime.date)->bool:
        """Returns True if ``day`` is a Monday to Friday."""
        return self._as_date(day).weekday() < 5
