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
  - b2-13b variants (latent size 2/4/16; dropout 0.2 after each hidden ELU; BatchNorm between each
    hidden Linear and its ELU) change only the network; data, training and early stopping are the same.
  - b2-15: drop removes features before scaling (REDUNDANT_FEATURES leaves 47 + odds Elo = 48 inputs).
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
SEED = 0


def autoencoder(latent_dim=LATENT_DIM, dropout=0.0, batch_norm=False):
    """Returns reduce(X_fit, X_all). Hidden blocks are Linear [-> BatchNorm] -> ELU [-> Dropout];
    the defaults are the b2-13 network (layers are created in the same order, so it is unchanged)."""
    def hidden(n_in, n_out):
        layers = [nn.Linear(n_in, n_out)]
        if batch_norm:
            layers.append(nn.BatchNorm1d(n_out))
        layers.append(nn.ELU())
        if dropout:
            layers.append(nn.Dropout(dropout))
        return layers

    def reduce(X_fit, X_all):
        width = X_fit.shape[1]
        torch.manual_seed(SEED)
        encoder = nn.Sequential(*hidden(width, 32), nn.Linear(32, latent_dim))
        model = nn.Sequential(encoder, *hidden(latent_dim, 32), nn.Linear(32, width))
        return train_encoder(encoder, model, X_fit, X_all)
    return reduce


def train_encoder(encoder, model, X_fit, X_all, max_epochs=500, patience=20, batch_size=64):
    n_fit = int(len(X_fit) * 0.8)
    x_fit, x_val = torch.tensor(X_fit[:n_fit], dtype=torch.float32), torch.tensor(X_fit[n_fit:], dtype=torch.float32)
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    generator = torch.Generator().manual_seed(SEED)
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


def latent_covariate(reduce, odds_elo, drop=()):
    def covariate(history: pd.DataFrame) -> pd.DataFrame:
        target_season = history.season.max()
        observed = history.sort_values("date", kind="stable").set_index("match_id")
        observed = observed[observed.season >= FEATURE_START]
        X = features().drop(columns=list(drop)).join(odds_elo(history)).loc[observed.index]
        fit_rows = (observed.season < target_season).to_numpy()
        scaler = StandardScaler().fit(X[fit_rows])
        Z = reduce(scaler.transform(X[fit_rows]), scaler.transform(X))
        return pd.DataFrame(Z, index=X.index, columns=[f"latent_{i}" for i in range(Z.shape[1])])
    return covariate
