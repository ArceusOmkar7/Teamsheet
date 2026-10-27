"""Registered forecasters for Phase B2 pre-registered experiments.

Inputs: Phase B history rows for every season up to and including the target season.
Outputs: per-match probabilities (p_home, p_draw, p_away) indexed by match_id for the target season.
Decisions: a forecaster may use a match's outcome only for forecasts of strictly later dates;
pre-closing odds may be inputs, closing odds only appear as references. No caches keyed on
file hashes (the harness leak probe scrambles outcomes in memory and must see a refit).
Market references keep only rows with valid odds; the harness reports their coverage.
Run: imported by experiments/b2_harness.py.
"""

import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.models.benchmark import LABELS
from src.models.devig import METHODS, devig
from src.models.phase_b_models import PROB_COLS, elo_features

MARKETS = {
    "b365_preclosing": ["B365H", "B365D", "B365A"],
    "b365_closing": ["B365CH", "B365CD", "B365CA"],
    "avg_preclosing": ["AvgH", "AvgD", "AvgA"],
    "avg_closing": ["AvgCH", "AvgCD", "AvgCA"],
}


def market(columns, method):
    def forecast(history: pd.DataFrame, season: str) -> pd.DataFrame:
        target = history[history.season == season].set_index("match_id")
        probs = pd.DataFrame(devig(target[columns].to_numpy(), method), index=target.index, columns=PROB_COLS)
        return probs.dropna()
    return forecast


def elo_lr(k=20, home_advantage=90, min_train_season="2007-2008"):
    """Phase B 'Elo expanded history' (validation-selected k/home) as a one-feature logit."""
    def forecast(history: pd.DataFrame, season: str) -> pd.DataFrame:
        elo = elo_features(history, k, home_advantage)
        observed = history.set_index("match_id")
        train = observed[(observed.season < season) & (observed.season >= min_train_season)]
        target = observed[observed.season == season]
        model = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=2000))
        model.fit(elo.loc[train.index, ["elo_diff"]], train.result_label.map(LABELS))
        return pd.DataFrame(model.predict_proba(elo.loc[target.index, ["elo_diff"]]), index=target.index, columns=PROB_COLS)
    return forecast


FORECASTERS = {"elo_lr": elo_lr()}
for _name, _columns in MARKETS.items():
    for _method in METHODS:
        FORECASTERS[f"{_name}_{_method}"] = market(_columns, _method)
