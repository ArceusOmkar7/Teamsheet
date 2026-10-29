"""TabNet forecasters (b2-14) on the production 61 features, the 61 plus odds Elo, and Elo alone.

Inputs: data/processed/match_features.csv (PRE_LINEUP_MATCH_FEATURES via experiments/b2_learners.py)
        and Elo covariates(history) computed from the visible history.
Outputs: tabnet(...) -> fit_predict(X, y, goal_diff, X_target) for experiments/b2_learners.learner;
         covariate_learner(fit_predict, covariate, min_train_season) -> harness forecaster.
Decisions:
  - pytorch-tabnet 4.1.0 TabNetClassifier on CPU with fixed seeds, so refits are bit-reproducible for
    the leak probe. Library defaults (n_d = n_a = 8, 3 steps, gamma 1.3, lambda_sparse 1e-3, Adam 2e-2,
    sparsemax masks) unless a variant overrides one; nothing is tuned.
  - Early stopping on the chronologically last 20% of training rows (log loss, patience 20, at most
    200 epochs); the best epoch's weights are kept. Batch 128, ghost batch 32, drop_last off: fold 1
    fits on 304 rows, and the library defaults (batch 1024, drop_last) would give no batch at all.
  - Inputs are standardized on the fit rows: TabNet's input BatchNorm has momentum 0.02, so raw Elo
    values (about 1500) would leave its running mean far off for many epochs.
  - pretrain: TabNetPretrainer (masking ratio 0.8) on the same fit rows only. Target-season features
    are not used, because each match's features summarise results up to its own date.
  - seeds: the forecast is the mean of the per-seed probabilities.
Run: imported by experiments/b2_candidates.py.
"""

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from src.models.benchmark import LABELS
from src.models.phase_b_models import PROB_COLS

FIT = dict(max_epochs=200, patience=20, batch_size=128, virtual_batch_size=32, drop_last=False)


def tabnet(seeds=(0,), pretrain=False, **params):
    """Returns fit_predict(X, y, goal_diff, X_target); params override TabNetClassifier defaults."""
    def fit_predict(X, y, goal_diff, X_target):
        from pytorch_tabnet.pretraining import TabNetPretrainer
        from pytorch_tabnet.tab_model import TabNetClassifier
        n_fit = int(len(X) * 0.8)
        scaler = StandardScaler().fit(X[:n_fit])
        x_fit, x_val, x_target = scaler.transform(X[:n_fit]), scaler.transform(X[n_fit:]), scaler.transform(X_target)
        probs = []
        for seed in seeds:
            pretrained = None
            if pretrain:
                pretrained = TabNetPretrainer(seed=seed, device_name="cpu", verbose=0, **params)
                pretrained.fit(x_fit, eval_set=[x_val], pretraining_ratio=0.8, **FIT)
            model = TabNetClassifier(seed=seed, device_name="cpu", verbose=0, **params)
            model.fit(x_fit, y[:n_fit], eval_set=[(x_val, y[n_fit:])], eval_metric=["logloss"],
                      from_unsupervised=pretrained, compute_importance=False, **FIT)
            probs.append(model.predict_proba(x_target))
        return np.mean(probs, axis=0)
    return fit_predict


def covariate_learner(fit_predict, covariate, min_train_season):
    """fit_predict on covariate(history) columns alone, refit before each target season on
    min_train_season .. the previous season (the Elo-only TabNet can use the full 2005/06+ history)."""
    def forecast(history: pd.DataFrame, season: str) -> pd.DataFrame:
        x = covariate(history)
        observed = history.sort_values("date", kind="stable").set_index("match_id")
        train = observed[(observed.season < season) & (observed.season >= min_train_season)]
        target = observed[observed.season == season]
        probs = fit_predict(x.loc[train.index].to_numpy(float), train.result_label.map(LABELS).to_numpy(),
                            (train.home_goals - train.away_goals).to_numpy(), x.loc[target.index].to_numpy(float))
        return pd.DataFrame(probs, index=target.index, columns=PROB_COLS)
    return forecast
