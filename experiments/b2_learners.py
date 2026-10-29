"""Learner-swap forecasters (b2-06) on the production 61-feature pre-lineup match features.

Inputs: data/processed/match_features.csv (PRE_LINEUP_MATCH_FEATURES, computed before kick-off,
        2020/21 onward) and the harness history for labels and goal differences, so the leak
        probe's outcome overwrites reach every fit.
Outputs: forecaster(history, season) -> p_home/p_draw/p_away for the target season.
Decisions: every learner is refit before each target season on all 2020/21+ seasons before it
(the production walk-forward folds); hyperparameters are fixed in advance and never tuned here.
gbdt_ensemble reproduces the production recipe (experiments/run_phase5d.py) with its persisted
simplex weights and temperature. TabM trains on CPU so refits are bit-reproducible for the leak
probe. TabPFN v2.5+ weights need a Prior Labs licence token: TABPFN_TOKEN is read from the
environment or the gitignored .env (only that key); TABPFN_NO_BROWSER is set so a missing token
fails instead of opening a browser.
Run: imported by experiments/b2_candidates.py; costs via python -m experiments.b2_learner_cost.
"""

import copy
import os

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from catboost import CatBoostClassifier
from dotenv import dotenv_values
from lightgbm import LGBMClassifier
from sklearn.preprocessing import QuantileTransformer, StandardScaler
from xgboost import XGBClassifier

from src.models.benchmark import LABELS
from src.models.phase_b_models import PROB_COLS
from src.models.splits import PRE_LINEUP_MATCH_FEATURES
from src.utils.config import BASE_DIR, PROCESSED_DIR

os.environ.setdefault("TABPFN_NO_BROWSER", "1")
if "TABPFN_TOKEN" not in os.environ and dotenv_values(BASE_DIR / ".env").get("TABPFN_TOKEN"):
    os.environ["TABPFN_TOKEN"] = dotenv_values(BASE_DIR / ".env")["TABPFN_TOKEN"]

FEATURES_PATH = PROCESSED_DIR / "match_features.csv"
FEATURE_START = "2020-2021"
# Production ensemble as persisted in models/best_ensemble_meta.json (retrained 2026-10-12).
PRODUCTION_WEIGHTS = (0.5966, 0.2116, 0.1633, 0.0285)  # CatBoost, XGBoost, LightGBM, MatchOrdinalNet
PRODUCTION_TEMPERATURE = 0.9723
# Optuna-tuned Phase 5C parameters, copied from experiments/run_phase5d.py.
LGB_PARAMS = dict(learning_rate=0.0408, num_leaves=8, max_depth=2, colsample_bytree=0.68, subsample=0.72,
                  reg_alpha=3.938, reg_lambda=5.379, min_child_samples=23, n_estimators=100,
                  random_state=42, verbosity=-1)
XGB_PARAMS = dict(learning_rate=0.0317, max_depth=2, colsample_bytree=0.59, subsample=0.77,
                  reg_alpha=2.890, reg_lambda=4.621, n_estimators=100, random_state=42, verbosity=0)
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
RESULT_ELO = ["home_team_elo", "away_team_elo", "elo_diff"]  # goal-margin Elo in the production features
# Features that are functions of other features (verified on match_features.csv, b2-15): eight exact
# home-minus-away or xG-form differences, three ratios and one product of other columns, and the two
# rotation scores (1 - starter availability, except where both are fill defaults).
REDUNDANT_FEATURES = ["elo_diff", "points_diff_last_5", "rest_days_diff", "xg_diff_form_last_5",
                      "expected_attack_vs_defense_home_edge", "expected_attack_vs_defense_away_edge",
                      "expected_creativity_clash_diff", "starter_availability_diff",
                      "expected_attack_vs_defense_ratio_home", "expected_attack_vs_defense_ratio_away",
                      "attack_dominance_ratio", "elo_x_rest_diff",
                      "home_squad_rotation_score", "away_squad_rotation_score"]

_features = None  # depends only on the feature file, never on outcomes


def features() -> pd.DataFrame:
    global _features
    if _features is None:
        _features = pd.read_csv(FEATURES_PATH).set_index("match_id")[PRE_LINEUP_MATCH_FEATURES]
    return _features


def learner(fit_predict, covariate=None, drop=()):
    """Wraps fit_predict(X_train, y_train, goal_diff_train, X_target) as a harness forecaster.
    covariate(history) adds columns computed from the visible history; drop removes features."""
    def forecast(history: pd.DataFrame, season: str) -> pd.DataFrame:
        observed = history.sort_values("date", kind="stable").set_index("match_id")
        train = observed[(observed.season < season) & (observed.season >= FEATURE_START)]
        target = observed[observed.season == season]
        X = features().drop(columns=list(drop))
        if covariate is not None:
            X = X.join(covariate(history))
        probs = fit_predict(X.loc[train.index].to_numpy(float), train.result_label.map(LABELS).to_numpy(),
                            (train.home_goals - train.away_goals).to_numpy(), X.loc[target.index].to_numpy(float))
        return pd.DataFrame(probs, index=target.index, columns=PROB_COLS)
    return forecast


def gbdt_ensemble(X, y, goal_diff, X_target):
    from experiments.run_phase5d import predict_ordinal_net, train_ordinal_net
    cb = CatBoostClassifier(iterations=150, learning_rate=0.03, depth=4, l2_leaf_reg=5.0,
                            loss_function="MultiClass", random_seed=42, verbose=0).fit(X, y)
    xgb = XGBClassifier(**XGB_PARAMS).fit(X, y)
    lgb = LGBMClassifier(**LGB_PARAMS).fit(X, y)
    scaler = StandardScaler().fit(X)
    net = train_ordinal_net(scaler.transform(X), y, goal_diff, epochs=45)
    parts = [cb.predict_proba(X_target), xgb.predict_proba(X_target), lgb.predict_proba(X_target),
             predict_ordinal_net(net, scaler.transform(X_target))]
    blend = sum(w * p for w, p in zip(PRODUCTION_WEIGHTS, parts))
    logits = np.log(np.clip(blend, 1e-7, 1 - 1e-7)) / PRODUCTION_TEMPERATURE
    return torch.softmax(torch.tensor(logits), dim=-1).numpy()


def tabpfn(version: str):
    def fit_predict(X, y, goal_diff, X_target):
        from tabpfn import TabPFNClassifier
        from tabpfn.constants import ModelVersion
        model = TabPFNClassifier.create_default_for_version(ModelVersion(version), device=DEVICE, random_state=0)
        return model.fit(X, y).predict_proba(X_target)
    return fit_predict


def tabm(X, y, goal_diff, X_target, seed=0, max_epochs=200, patience=16, batch_size=256):
    """TabM.make defaults (k=32, 3 x 512, dropout 0.1); AdamW 2e-3 / 3e-4; early stopping on the
    chronologically last 20% of training rows; prediction = mean of the k submodels' probabilities."""
    import tabm as tabm_lib
    torch.manual_seed(seed)
    n_fit = int(len(X) * 0.8)
    qt = QuantileTransformer(n_quantiles=min(1000, n_fit), output_distribution="normal", random_state=seed).fit(X[:n_fit])
    as_tensor = lambda a: torch.as_tensor(qt.transform(a), dtype=torch.float32)
    x_fit, x_val, x_target = as_tensor(X[:n_fit]), as_tensor(X[n_fit:]), as_tensor(X_target)
    y_fit, y_val = torch.tensor(y[:n_fit]), torch.tensor(y[n_fit:])
    model = tabm_lib.TabM.make(n_num_features=X.shape[1], d_out=3)
    optimizer = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=3e-4)
    mean_proba = lambda x: torch.softmax(model(x), dim=-1).mean(dim=1)
    generator = torch.Generator().manual_seed(seed)
    best, best_state, wait = np.inf, None, 0
    for _ in range(max_epochs):
        model.train()
        for idx in torch.randperm(n_fit, generator=generator).split(batch_size):
            logits = model(x_fit[idx])
            loss = F.cross_entropy(logits.flatten(0, 1), y_fit[idx].repeat_interleave(model.k))
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
        model.eval()
        with torch.no_grad():
            val_loss = F.nll_loss(torch.log(mean_proba(x_val)), y_val).item()
        if val_loss < best:
            best, best_state, wait = val_loss, copy.deepcopy(model.state_dict()), 0
        else:
            wait += 1
            if wait >= patience:
                break
    model.load_state_dict(best_state)
    model.eval()
    with torch.no_grad():
        return mean_proba(x_target).numpy()


LEARNERS = {"gbdt_ensemble": gbdt_ensemble, "tabpfn_v2": tabpfn("v2"), "tabpfn_v3_5": tabpfn("v3.5"), "tabm": tabm}
