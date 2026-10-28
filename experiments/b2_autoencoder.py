"""Autoencoder and PCA compressions of the production 61 features plus odds Elo (b2-13).

Inputs: data/processed/match_features.csv (PRE_LINEUP_MATCH_FEATURES via experiments/b2_learners.py)
        and an odds-Elo covariate(history) computed from the visible history.
Outputs: latent_covariate(reduce, odds_elo)(history) -> LATENT_DIM columns per 2020/21+ match_id.
Decisions:
  - The target season is the latest season in the visible history (the harness passes seasons up
    to and including it); scaler, autoencoder and PCA see only 2020/21 .. previous-season rows.
  - Inputs are the 61 features plus odds_elo_diff (62), standardized on the training rows.
  - Autoencoder 62-32-8-32-62 with ELU and a linear bottleneck, MSE, AdamW 1e-3 / 1e-4, batch 64,
    early stopping on the chronologically last 20% of training rows (patience 20, at most 500
    epochs). CPU with seed 0, so refits are bit-reproducible for the leak probe. Nothing is tuned.
  - PCA with the same 8 components is the linear control.
Run: imported by experiments/b2_candidates.py.
"""

import copy

import numpy as np
import pandas as pd
import torch
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from torch import nn

from experiments.b2_learners import FEATURE_START, features

LATENT_DIM = 8


def autoencoder(X_fit, X_all, seed=0, max_epochs=500, patience=20, batch_size=64):
    torch.manual_seed(seed)
    n_fit = int(len(X_fit) * 0.8)
    x_fit, x_val = torch.tensor(X_fit[:n_fit], dtype=torch.float32), torch.tensor(X_fit[n_fit:], dtype=torch.float32)
    width = X_fit.shape[1]
    encoder = nn.Sequential(nn.Linear(width, 32), nn.ELU(), nn.Linear(32, LATENT_DIM))
    model = nn.Sequential(encoder, nn.Linear(LATENT_DIM, 32), nn.ELU(), nn.Linear(32, width))
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    generator = torch.Generator().manual_seed(seed)
    best, best_state, wait = np.inf, None, 0
    for _ in range(max_epochs):
        model.train()
        for idx in torch.randperm(n_fit, generator=generator).split(batch_size):
            loss = nn.functional.mse_loss(model(x_fit[idx]), x_fit[idx])
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
        model.eval()
        with torch.no_grad():
            val_loss = nn.functional.mse_loss(model(x_val), x_val).item()
        if val_loss < best:
            best, best_state, wait = val_loss, copy.deepcopy(model.state_dict()), 0
        else:
            wait += 1
            if wait >= patience:
                break
    model.load_state_dict(best_state)
    model.eval()
    with torch.no_grad():
        return encoder(torch.tensor(X_all, dtype=torch.float32)).numpy()


def pca(X_fit, X_all):
    return PCA(n_components=LATENT_DIM, random_state=0).fit(X_fit).transform(X_all)


def latent_covariate(reduce, odds_elo):
    def covariate(history: pd.DataFrame) -> pd.DataFrame:
        target_season = history.season.max()
        observed = history.sort_values("date", kind="stable").set_index("match_id")
        observed = observed[observed.season >= FEATURE_START]
        X = features().join(odds_elo(history)).loc[observed.index]
        fit_rows = (observed.season < target_season).to_numpy()
        scaler = StandardScaler().fit(X[fit_rows])
        Z = reduce(scaler.transform(X[fit_rows]), scaler.transform(X))
        return pd.DataFrame(Z, index=X.index, columns=[f"latent_{i}" for i in range(LATENT_DIM)])
    return covariate
