# SLP Generator

Generate German **standard load profiles (SLP)** for electricity according to the [BDEW](https://www.bdew.de/energie/standardlastprofile-strom/) methodology, based on the profile tables of the 2025 edition (`H25`, `P25`, `S25`, `G25`, `L25`).

The package turns the published profile tables into 15-minute load time series for a chosen period, federal state and annual energy consumption.

> [!NOTE]
> This is an independent, community implementation. It is not affiliated with or endorsed by BDEW. The profile data is published by BDEW; see [Data source](#data-source).

## Features

- All five profiles of the 2025 edition: households (`H25`), households with photovoltaic system (`P25`), households with PV and battery storage (`S25`), commercial (`G25`) and agriculture (`L25`).
- Correct day-type classification (working day / Saturday / Sunday-holiday), including state-specific German public holidays for all 16 federal states.
- BDEW dynamisation for the household profiles.
- Scaling to any annual energy consumption.
- Output as a fast [`polars`](https://pola.rs) DataFrame.
- The 2025 profile table is bundled with the package; a custom table can be passed instead.

## Installation

The package is distributed via GitHub. Install the latest state of the default branch:

```bash
pip install git+https://github.com/rvn02/slp-generator.git
```

Requires Python 3.12 or newer.

### From source (development)

```bash
git clone https://github.com/rvn02/slp-generator.git
cd slp-generator
pip install -e ".[dev]"
pytest
```

## Quickstart

```python
import datetime

from slp_generator import Profile, SlpGenerator, State

gen = SlpGenerator()  # uses the bundled BDEW profile table (2025 edition)

df = gen.get(
    start=datetime.datetime(2025, 1, 1),
    end=datetime.datetime(2025, 1, 7, 23, 45),
    slp_id=Profile.H25,
    state=State.BY,                     # Bavaria: Jan 6 (Epiphany) is a public holiday
    annual_energy_consumption=5000.0,   # kWh/a
)

print(df)
```

`get` returns one row per 15-minute interval, sorted by time, with both boundaries inclusive.

## Output

| Column | Description |
|---|---|
| `time` | Timestamp of the end of the 15-minute interval. |
| `month` | Calendar month of the day (1–12). |
| `day_type` | Day type code of the day: `wt` (working day), `sa` (Saturday), `ft` (Sunday/holiday), see `DayType`. |
| `normalized_static_energy` | Static table value in kWh per 15-minute interval, normalised to 1,000,000 kWh/a. |
| `day_of_year` | Ordinal day of the year (1–366). |
| `dynamic_factor` | BDEW dynamisation factor; only present for `H25`, `P25` and `S25`. |
| `normalized_energy` | Energy after dynamisation in kWh per 15-minute interval, normalised to 1,000,000 kWh/a. |
| `energy` | Energy in kWh consumed in the 15-minute interval ending at `time`, scaled to `annual_energy_consumption`. |
| `power` | Average power in kW over the 15-minute interval (`energy / 0.25 h`). |

The `energy` column holds the energy consumed in the 15 minutes ending at `time`, in kWh; `power` is the average power over that interval in kW. Summing `energy` over a full year yields approximately `annual_energy_consumption` (deviations below 0.5 % stem from the rounding of the published table values).

## Methodology

The implementation follows the BDEW method for standard load profiles (2025 edition):

1. **Day types.** Each calendar day is classified as working day (`WT`), Saturday (`SA`) or Sunday/public holiday (`FT`). Public holidays are resolved per federal state with the [`holidays`](https://github.com/vacanza/python-holidays) package.
2. **Static profile values.** For each combination of month and day type, the quarter-hourly values are taken from the BDEW profile table. In the table, all profiles are normalised to an annual energy consumption of 1,000,000 kWh.
3. **Dynamisation.** The household profiles `H25`, `P25` and `S25` are scaled with the BDEW dynamisation factor, a fourth-order polynomial of the day of the year `d`:

   ```
   F(d) = -3.92e-10*d^4 + 3.2e-7*d^3 - 7.02e-5*d^2 + 2.1e-3*d + 1.24
   ```

   This models the seasonal variation of household consumption. The commercial (`G25`) and agricultural (`L25`) profiles are used without dynamisation.
4. **Normalisation.** The normalised profile is scaled by `annual_energy_consumption / 1,000,000`.

For the original definitions see the BDEW publication accompanying the profile tables: <https://www.bdew.de/energie/standardlastprofile-strom/>.

## Module structure

```mermaid
classDiagram
    direction TB

    class SlpGenerator {
        +__init__(profile_table_path)
        +get(start, end, slp_id, state, annual_energy_consumption) pl.DataFrame
    }

    class SlpCalendar {
        +get_day_type(day, state) DayType
        -_is_public_holiday(day, state) bool
        -_is_sunday(day) bool
        -_is_working_day(day) bool
    }

    class SlpData {
        +__init__(bdew_table_path)
        +get_day(profile, month, day_type) pl.DataFrame
    }

    namespace constants {
        class State {
            <<enumeration>>
            GLOBAL
            BB
            BE
            BW
            BY
            HB
            HE
            HH
            MV
            NI
            NW
            RP
            SH
            SL
            SN
            ST
            TH
        }
        class DayType {
            <<enumeration>>
            WT
            SA
            FT
        }
        class Profile {
            <<enumeration>>
            H25
            P25
            S25
            G25
            L25
        }
    }

    SlpGenerator --> SlpCalendar : day-type classification
    SlpGenerator --> SlpData : static profile values
    SlpCalendar ..> DayType : returns
    SlpCalendar ..> State : state holidays
    SlpData ..> DayType : day type key
    SlpData ..> Profile : profile key
```

`SlpGenerator` is the only public class; `SlpData` (parsing of the BDEW profile table) and `SlpCalendar` (day-type classification with state-specific public holidays) are internal helpers that draw on the same shared enumerations. The `constants` namespace corresponds to `slp_generator/constants.py` and holds the three shared enumerations. `get()` drives the four-step pipeline described under [Methodology](#methodology).

## Using a different profile table

The bundled table is the 2025 edition. To use another edition or a locally modified table, pass its path to the constructor:

```python
gen = SlpGenerator(profile_table_path="path/to/BDEW_SLP.xlsx")
```

The table must follow the published BDEW layout: one sheet per profile, a `[kWh]` marker row, and one column per combination of month (1–12) and day type.

## Data source

The bundled profile table is downloaded from <https://www.bdew.de/energie/standardlastprofile-strom/> (2025 edition). The profiles are published by BDEW (Bundesverband der Energie- und Wasserwirtschaft e.V.). This package is not affiliated with BDEW.

## Development

```bash
pip install -e ".[dev]"
pytest
ruff check .
```

## License

MIT — see [LICENCE](LICENCE). The BDEW profile data remains the property of BDEW.
