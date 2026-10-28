"""Low-expectation context covariates for Phase B2 experiments b2-11 and b2-11b.

Inputs: Phase B history rows; Football-Data season files (data/phase_b/raw/E0_*.csv for 2005/06-
        2019/20, data/raw/football_data/E0_*.csv from 2020/21) for referees; Open-Meteo kick-off
        weather in data/raw/weather/matches_weather_raw.csv (2020/21 onward).
Outputs: covariate(history) -> DataFrame indexed by match_id, for every history row.
Decisions:
  - Rest: days since each club's previous Premier League match, capped at 14 (also for a club's
    first match in the data). Cup and European matches are not in the data, so this is league
    rest only.
  - Referee: a referee's home-win tendency relative to the league, from residuals 1[home win] minus
    the de-vigged Bet365 pre-closing P(home) over earlier league matches (strictly earlier dates):
    (referee residual sum - referee matches x league mean residual) / (referee matches + 50).
    Names are normalised (dots and repeated spaces removed; a truncated name that is a prefix of a
    single chain of longer names maps to the longest, e.g. 'D Gallagh' -> 'D Gallagher').
    Matches without a referee or odds add nothing; a referee with no history gets 0.
  - Weather: observed kick-off temperature, rain and wind. At forecast time only a weather
    forecast would exist, so this is an upper bound on what weather could add.
Run: imported by experiments/b2_candidates.py.
"""

import re

import numpy as np
import pandas as pd

from src.data_collection.historical_backfill import OUT_DIR, team_id
from src.models.devig import devig
from src.utils.config import RAW_DIR, RAW_FOOTBALL_DATA_DIR

REST_CAP = 14
REFEREE_PRIOR = 50
_referees = None


def rest_covariate(history: pd.DataFrame) -> pd.DataFrame:
    frame = history.sort_values(["date", "match_id"], kind="stable")
    last, rows = {}, []
    for m in frame.itertuples():
        rest = [min((m.date - last[t]).days, REST_CAP) if t in last else REST_CAP for t in (m.home_team_id, m.away_team_id)]
        rows.append((m.match_id, *rest))
        last[m.home_team_id] = last[m.away_team_id] = m.date
    return pd.DataFrame(rows, columns=["match_id", "rest_home", "rest_away"]).set_index("match_id").reindex(history.match_id)


def referee_table() -> pd.Series:
    """match_id -> normalised referee name from every Football-Data season file."""
    global _referees
    if _referees is None:
        files = sorted((OUT_DIR / "raw").glob("E0_*.csv")) + sorted(RAW_FOOTBALL_DATA_DIR.glob("E0_*.csv"))
        parts = []
        for path in files:
            raw = pd.read_csv(path, encoding="latin-1").dropna(subset=["HomeTeam", "AwayTeam"])
            year = 2000 + int(path.stem[3:5])
            ids = str(year) + "_" + raw.HomeTeam.map(team_id) + "_VS_" + raw.AwayTeam.map(team_id)
            names = raw.Referee.astype("string").str.replace(".", "", regex=False).str.replace(r"\s+", " ", regex=True).str.strip()
            parts.append(pd.Series(names.to_numpy(), index=ids.to_numpy()))
        table = pd.concat(parts)
        table = table[~table.index.duplicated(keep="last")]
        names = sorted(table.dropna().unique())
        full = {}
        for name in names:
            longer = [n for n in names if n.startswith(name)]
            longest = max(longer, key=len)
            if all(longest.startswith(n) for n in longer):  # one chain of truncations
                full[name] = longest
        _referees = table.map(lambda n: full.get(n, n) if isinstance(n, str) else n)
    return _referees


def referee_covariate(history: pd.DataFrame) -> pd.DataFrame:
    frame = history.sort_values(["date", "match_id"], kind="stable").copy()
    frame["referee"] = frame.match_id.map(referee_table())
    p_home = devig(frame[["B365H", "B365D", "B365A"]].to_numpy(), "proportional")[:, 0]
    frame["residual"] = (frame.result_label == "H").astype(float) - p_home
    total, count, values = {}, {}, {}
    league_total, league_count = 0.0, 0
    for _, day in frame.groupby("date", sort=True):
        league_mean = league_total / league_count if league_count else 0.0
        for m in day.itertuples():
            ref = m.referee
            n = count.get(ref, 0)
            values[m.match_id] = (total.get(ref, 0.0) - n * league_mean) / (n + REFEREE_PRIOR) if isinstance(ref, str) else 0.0
        for m in day.itertuples():
            if isinstance(m.referee, str) and np.isfinite(m.residual):
                total[m.referee] = total.get(m.referee, 0.0) + m.residual
                count[m.referee] = count.get(m.referee, 0) + 1
                league_total += m.residual
                league_count += 1
    return pd.DataFrame({"referee_home_bias": pd.Series(values)}).reindex(history.match_id)


def weather_covariate(history: pd.DataFrame) -> pd.DataFrame:
    raw = pd.read_csv(RAW_DIR / "weather" / "matches_weather_raw.csv")
    raw["date"] = pd.to_datetime(raw.Date)
    raw["home_team_id"] = raw.HomeTeam.map(team_id)
    cols = ["weather_temp_c", "weather_rain", "weather_wind_kmh"]
    keyed = raw.drop_duplicates(["date", "home_team_id"]).set_index(["date", "home_team_id"])[cols]
    index = pd.MultiIndex.from_arrays([history.date, history.home_team_id])
    return pd.DataFrame(keyed.reindex(index).to_numpy(), index=history.match_id, columns=cols)
