"""FotMob team xG and xG on target (xGOT) as Elo ratings for the score model (b2-17).

Inputs: data/phase_b/b2/fotmob_xg.csv, a frozen extract built once from the FotMob tables
        (data/raw/fotmob/fotmob_team_match_stats.csv + fotmob_match_crosswalk.csv) by
        python -m experiments.b2_fotmob --build. Live refreshes rewrite the FotMob tables, so the
        experiment reads only this extract, which the harness hashes.
Outputs: fotmob_elo_covariate(kind, k, home_advantage)(history) -> fm_<kind>_elo_diff per match_id
         for matches from 2020/21 (earlier rows are absent; no fit uses them).
Decisions:
  - FotMob shot data starts in 2020/21, so the rating starts there from equal ratings (2020/21 is the
    warm-up; target_elo's promotion rule applies from 2021/22).
  - The rating moves toward the xG-implied expected score of each played match (P(H) + P(D)/2 under
    independent Poisson goals, src/models/ratings.xg_expected_score), with FotMob's team xG or xGOT as
    the rates. A match missing either side's value does not update (xGOT is missing for 12 matches).
  - Team xG is FotMob's own team figure, not the sum of shot xG (they differ in ~21% of matches).
  - xG and xGOT come from outside the harness history, so the leak probe cannot overwrite them;
    tests/test_b2_fotmob.py checks that changing later matches' values leaves earlier ratings unchanged.
Run: python -m experiments.b2_fotmob --build   (writes the extract; refuses to overwrite it)
"""

import sys

import pandas as pd

from src.data_collection.fotmob_fetcher import RAW_FOTMOB_DIR
from src.data_collection.historical_backfill import OUT_DIR
from src.models.ratings import target_elo, xg_expected_score

FOTMOB_XG_PATH = OUT_DIR / "b2" / "fotmob_xg.csv"
FIRST_SEASON, LAST_SEASON = "2020-2021", "2025-2026"
KEYS = {"expected_goals": "xg", "expected_goals_on_target": "xgot"}
_xg = None  # depends only on the frozen extract, never on harness outcomes


def build_extract(history: pd.DataFrame) -> pd.DataFrame:
    """Home/away FotMob team xG and xGOT for every harness match from FIRST_SEASON to LAST_SEASON."""
    stats = pd.read_csv(RAW_FOTMOB_DIR / "fotmob_team_match_stats.csv")
    stats = stats[stats.period.eq("All") & stats.group.eq("expected_goals") & stats.key.isin(list(KEYS))]
    wide = stats.drop_duplicates(["match_id", "key"]).pivot(index="match_id", columns="key", values=["home", "away"])
    wide.columns = [f"{side}_{KEYS[key]}" for side, key in wide.columns]
    crosswalk = pd.read_csv(RAW_FOTMOB_DIR / "fotmob_match_crosswalk.csv").dropna(subset=["match_id"])
    out = crosswalk.set_index("fotmob_match_id").join(wide).set_index("match_id")
    out = out[[f"{s}_{k}" for k in KEYS.values() for s in ("home", "away")]].apply(pd.to_numeric, errors="coerce")
    wanted = history[(history.season >= FIRST_SEASON) & (history.season <= LAST_SEASON)].match_id
    missing = wanted[~wanted.isin(out.index)]
    if len(missing):
        raise ValueError(f"{len(missing)} harness matches have no FotMob match, e.g. {missing.tolist()[:3]}")
    out = out.loc[wanted]
    if out[["home_xg", "away_xg"]].isna().any().any():
        raise ValueError("FotMob team xG missing for a harness match")
    return out


def fotmob_xg() -> pd.DataFrame:
    global _xg
    if _xg is None:
        _xg = pd.read_csv(FOTMOB_XG_PATH, index_col="match_id")
    return _xg


def fotmob_elo_covariate(kind: str, k: float, home_advantage: float):
    def covariate(history: pd.DataFrame) -> pd.DataFrame:
        part = history[history.season >= FIRST_SEASON]
        values = fotmob_xg().reindex(part.match_id)
        home, away = values[f"home_{kind}"], values[f"away_{kind}"]
        played = home.notna() & away.notna()
        target = {m: xg_expected_score(h, a) for m, h, a in zip(values.index[played], home[played], away[played])}
        return target_elo(part, target, k, home_advantage).rename(columns={"elo_diff": f"fm_{kind}_elo_diff"})
    return covariate


if __name__ == "__main__":
    if "--build" not in sys.argv:
        sys.exit(__doc__)
    if FOTMOB_XG_PATH.exists():
        sys.exit(f"{FOTMOB_XG_PATH} exists; it is frozen for b2-17. Delete it only to start a new experiment.")
    extract = build_extract(pd.read_csv(OUT_DIR / "history.csv"))
    FOTMOB_XG_PATH.parent.mkdir(parents=True, exist_ok=True)
    extract.to_csv(FOTMOB_XG_PATH)
    print(f"{len(extract)} matches -> {FOTMOB_XG_PATH}; xGOT missing for {int(extract.home_xgot.isna().sum())} matches")
