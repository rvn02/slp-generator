"""Enumerations that define the public vocabulary of the package.

This module defines the supported load profiles, the day types of the BDEW
profile tables, and the German federal states used to resolve public
holidays.
"""

from enum import Enum, StrEnum, auto


class State(Enum):
    """German federal states, used to resolve state-specific public holidays.

    Public holidays differ between the German federal states (e.g. Epiphany
    is a holiday in Bavaria but not in Berlin), so the day type of a date
    depends on the state in which the customer is located.

    Members:
        GLOBAL: Nationwide German public holidays only. Use this if the
            federal state is unknown or if state-specific holidays should
            be ignored.
        BB: Brandenburg.
        BE: Berlin.
        BW: Baden-Württemberg.
        BY: Bayern (Bavaria).
        HB: Bremen.
        HE: Hessen (Hesse).
        HH: Hamburg.
        MV: Mecklenburg-Vorpommern.
        NI: Niedersachsen (Lower Saxony).
        NW: Nordrhein-Westfalen (North Rhine-Westphalia).
        RP: Rheinland-Pfalz (Rhineland-Palatinate).
        SH: Schleswig-Holstein.
        SL: Saarland.
        SN: Sachsen (Saxony).
        ST: Sachsen-Anhalt (Saxony-Anhalt).
        TH: Thüringen (Thuringia).
    """

    GLOBAL = auto()
    BB = auto()
    BE = auto()
    BW = auto()
    BY = auto()
    HB = auto()
    HE = auto()
    HH = auto()
    MV = auto()
    NI = auto()
    NW = auto()
    RP = auto()
    SH = auto()
    SL = auto()
    SN = auto()
    ST = auto()
    TH = auto()


class Profile(StrEnum):
    """Standard load profiles of the BDEW 2025 edition.

    Each profile represents one customer group and provides the normalised
    quarter-hourly load of that group, as published in the 2025 revision of
    the BDEW standard load profiles for electricity. All profiles are
    normalised to an annual energy consumption of 1,000,000 kWh.

    Members:
        H25: Household.
        P25: Household with photovoltaic system.
        S25: Household with photovoltaic system and battery storage.
        G25: Commercial ("Gewerbe").
        L25: Agriculture ("Landwirtschaft").
    """

    H25 = 'H25'
    P25 = 'P25'
    S25 = 'S25'
    G25 = 'G25'
    L25 = 'L25'


class DayType(StrEnum):
    """Day types used by the BDEW profile tables.

    The BDEW methodology classifies every calendar date into one of three
    day types; the profile tables provide separate quarter-hourly values
    for each of them.

    Members:
        WT: Working day ("Werktag"): Monday to Friday that is not a public
            holiday.
        SA: Saturday.
        FT: Sunday or public holiday ("Sonn- und Feiertag").
    """

    SA = auto()
    FT = auto()
    WT = auto()
