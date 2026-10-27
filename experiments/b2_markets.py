"""Build the Phase B2 market table: average 1X2, Asian-handicap and over/under 2.5 odds.

Inputs: the same validated Football-Data season files as historical_backfill (2005/06-2025/26).
Outputs: data/phase_b/b2/markets.csv indexed by match_id, harmonised across providers:
  avg_pre_{h,d,a}, ah_pre_line, ah_pre_{home,away}, ou_pre_{over,under}  (pre-closing averages)
  avg_close_{h,d,a}, ah_close_line, ah_close_{home,away}, ou_close_{over,under}  (2019/20 onward)
  odds_provider: 'betbrain' (Bb* columns, to 2018/19) or 'oddsportal' (Avg* columns, 2019/20 onward).
Decisions: history.csv is left untouched (Phase B provenance pins its hash); rows and match ids come
from historical_backfill.normalize_results and must agree with history.csv; missing or invalid odds
stay NaN, never imputed. Football-Data's AH line is the handicap added to the home side's goals.
Run: python -m experiments.b2_markets
"""

import numpy as np
import pandas as pd

from src.data_collection.historical_backfill import OUT_DIR, normalize_results
from src.utils.config import RAW_FOOTBALL_DATA_DIR

MARKETS_PATH = OUT_DIR / "b2" / "markets.csv"
# harmonised column -> (Football-Data name from 2019/20, BetBrain name before 2019/20)
COLUMNS = {
    "avg_pre_h": ("AvgH", "BbAvH"), "avg_pre_d": ("AvgD", "BbAvD"), "avg_pre_a": ("AvgA", "BbAvA"),
    "ah_pre_line": ("AHh", "BbAHh"), "ah_pre_home": ("AvgAHH", "BbAvAHH"), "ah_pre_away": ("AvgAHA", "BbAvAHA"),
    "ou_pre_over": ("Avg>2.5", "BbAv>2.5"), "ou_pre_under": ("Avg<2.5", "BbAv<2.5"),
    "avg_close_h": ("AvgCH", None), "avg_close_d": ("AvgCD", None), "avg_close_a": ("AvgCA", None),
    "ah_close_line": ("AHCh", None), "ah_close_home": ("AvgCAHH", None), "ah_close_away": ("AvgCAHA", None),
    "ou_close_over": ("AvgC>2.5", None), "ou_close_under": ("AvgC<2.5", None),
}


def season_path(year: int):
    code = f"{year % 100:02d}{(year + 1) % 100:02d}"
    path = RAW_FOOTBALL_DATA_DIR / f"E0_{code}.csv"
    return path if path.exists() else OUT_DIR / "raw" / f"E0_{code}.csv"


def season_markets(raw: pd.DataFrame, year: int) -> pd.DataFrame:
    results = normalize_results(raw, year)
    raw = raw.loc[results.index]
    out = pd.DataFrame({"match_id": results.match_id, "home_goals": results.home_goals,
                        "away_goals": results.away_goals})
    modern = "AvgH" in raw
    for name, (new, old) in COLUMNS.items():
        source = new if modern else old
        out[name] = pd.to_numeric(raw[source], errors="coerce") if source and source in raw else np.nan
    odds = out[[c for c in COLUMNS if "line" not in c]]
    if (odds.notna() & ~(odds > 1)).any().any():
        raise ValueError(f"{year}: decimal odds must exceed 1")
    for line in ["ah_pre_line", "ah_close_line"]:
        quarters = out[line].dropna() * 4
        if not np.allclose(quarters, quarters.round()):
            raise ValueError(f"{year}: {line} is not a quarter-goal handicap")
    out["odds_provider"] = "oddsportal" if modern else "betbrain"
    return out.set_index("match_id")


def build(start_year: int = 2005, end_year: int = 2025) -> pd.DataFrame:
    table = pd.concat([season_markets(pd.read_csv(season_path(y), encoding="utf-8-sig"), y)
                       for y in range(start_year, end_year + 1)])
    history = pd.read_csv(OUT_DIR / "history.csv").set_index("match_id")
    if set(table.index) != set(history.index):
        raise ValueError("Market table match ids disagree with history.csv")
    for col in ["home_goals", "away_goals"]:
        if not table[col].eq(history.loc[table.index, col]).all():
            raise ValueError(f"Market table {col} disagrees with history.csv")
    table = table.drop(columns=["home_goals", "away_goals"])
    MARKETS_PATH.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(MARKETS_PATH)
    return table


if __name__ == "__main__":
    built = build()
    print(f"{len(built)} matches -> {MARKETS_PATH}")
    print(built.notna().groupby(built.odds_provider).sum().T.to_string())
