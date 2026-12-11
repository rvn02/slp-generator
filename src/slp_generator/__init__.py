"""Generate German standard load profiles (SLP) for electricity.

This package implements the BDEW methodology for synthetic standard load
profiles (2025 edition): static quarter-hourly profile values are combined
with a German holiday calendar and the BDEW dynamisation function, and
scaled to a customer's annual energy consumption.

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

from .constants import DayType, Profile, State
from .generator import SlpGenerator

__all__ = ["DayType", "Profile", "SlpGenerator", "State"]
__version__ = "0.1.0"
