"""Registered forecasters for Phase B2 pre-registered experiments.

Inputs: Phase B history rows for every season up to and including the target season.
Outputs: per-match probabilities (p_home, p_draw, p_away) indexed by match_id for the target season.
Decisions: a forecaster may use a match's outcome only for forecasts of strictly later dates;
pre-closing odds may be inputs, closing odds only appear as references. No caches keyed on
file hashes (the harness leak probe scrambles outcomes in memory and must see a refit).
Market references keep only rows with valid odds; the harness reports their coverage.
AH + over/under forecasters (src/models/ah_market.py) read data/phase_b/b2/markets.csv and skip
matches without those odds; specs must list them under allow_missing_inputs.
Run: imported by experiments/b2_harness.py.
"""

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar
from sklearn.linear_model import LogisticRegression, PoissonRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from experiments.b2_autoencoder import autoencoder, latent_covariate, pca
from experiments.b2_context import importance_covariate, no_crowd_covariate
from experiments.b2_context_checks import referee_covariate, rest_covariate, weather_covariate
from experiments.b2_players import player_rating_covariate
from experiments.b2_learners import LEARNERS, REDUNDANT_FEATURES, RESULT_ELO, gbdt_ensemble, learner
from experiments.b2_markets import MARKETS_PATH
from experiments.b2_fotmob import FIRST_SEASON as FM_FIRST_SEASON, fotmob_elo_covariate, fotmob_xg
from experiments.b2_fotmob_context import congestion_covariate, manager_covariate, xi_rating_covariate
from experiments.b2_match_stats import form_covariate, match_stats, sot_elo_covariate
from experiments.b2_tabnet import covariate_learner, tabnet
from src.models.ah_market import implied_1x2
from src.models.benchmark import LABELS, log_loss_per_match
from src.models.devig import METHODS, devig
from src.models.market_stack import LogLinearPool
from src.models.phase_b_models import PROB_COLS, elo_features
from src.models.ratings import odds_elo, pi_ratings, target_elo, xg_elo, xg_expected_score
from src.models.score_model import score_matrix_1x2
from src.features.squad_value import SquadValues, validate_club_codes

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


def covariate_lr(covariate, min_train_season="2007-2008"):
    """One-covariate multinomial logit refit before each target season on earlier seasons."""
    def forecast(history: pd.DataFrame, season: str) -> pd.DataFrame:
        x = covariate(history)
        observed = history.set_index("match_id")
        train = observed[(observed.season < season) & (observed.season >= min_train_season)]
        target = observed[observed.season == season]
        model = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=2000))
        model.fit(x.loc[train.index], train.result_label.map(LABELS))
        return pd.DataFrame(model.predict_proba(x.loc[target.index]), index=target.index, columns=PROB_COLS)
    return forecast


def b365_preclosing_probs(history: pd.DataFrame) -> pd.DataFrame:
    """Proportional de-vigged Bet365 pre-closing probabilities (the b2-01a default) for every row."""
    frame = history.set_index("match_id")
    probs = devig(frame[MARKETS["b365_preclosing"]].to_numpy(), "proportional")
    return pd.DataFrame(probs, index=frame.index, columns=PROB_COLS).dropna()


def pi_covariate(history: pd.DataFrame) -> pd.DataFrame:
    return pi_ratings(history)[["pi_gd"]]


def odds_elo_covariate(k: float, home_advantage: float):
    def covariate(history: pd.DataFrame) -> pd.DataFrame:
        return odds_elo(history, b365_preclosing_probs(history), k, home_advantage)[["odds_elo_diff"]]
    return covariate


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


RHO_GRID = np.round(np.arange(-0.25, 0.0501, 0.025), 3)
_markets = None
_ah_cache = {}  # (match_id, timing, rho) -> probabilities; depends only on that match's odds


def market_table() -> pd.DataFrame:
    global _markets
    if _markets is None:
        _markets = pd.read_csv(MARKETS_PATH, index_col="match_id")
    return _markets


def ah_ou_probs(ids, timing: str, rho: float) -> pd.DataFrame:
    """AH + over/under implied 1X2 for ids whose inputs exist; missing inputs are skipped."""
    cols = [f"ah_{timing}_line", f"ah_{timing}_home", f"ah_{timing}_away", f"ou_{timing}_over", f"ou_{timing}_under"]
    inputs = market_table().loc[ids, cols].dropna()
    rows = []
    for match_id, odds in zip(inputs.index, inputs.itertuples(index=False)):
        key = (match_id, timing, rho)
        if key not in _ah_cache:
            _ah_cache[key] = implied_1x2(*odds, rho=rho)
        rows.append(_ah_cache[key])
    return pd.DataFrame(np.array(rows).reshape(-1, 3), index=inputs.index, columns=PROB_COLS)


def ah_ou(timing: str, fit_rho: bool):
    """Market 1X2 from AH + O/U; DC rho chosen on all earlier seasons' pre-closing markets."""
    def forecast(history: pd.DataFrame, season: str) -> pd.DataFrame:
        rho = 0.0
        if fit_rho:
            train = history[history.season < season].set_index("match_id")
            losses = {}
            for value in RHO_GRID:
                try:
                    probs = ah_ou_probs(train.index, "pre", value)
                except ValueError as exc:  # rho infeasible for some training match: not a candidate
                    if "Dixon-Coles" not in str(exc):
                        raise
                    continue
                y = train.loc[probs.index, "result_label"].map(LABELS).to_numpy()
                losses[value] = log_loss_per_match(probs.to_numpy(), y).mean()
            rho = min(losses, key=losses.get)
            edge = " (grid edge)" if rho in (RHO_GRID[0], RHO_GRID[-1]) else ""
            print(f"ah_ou {timing} {season}: rho={rho}{edge} from {len(train)} earlier matches", flush=True)
        target = history.loc[history.season == season, "match_id"]
        return ah_ou_probs(target, timing, rho)
    return forecast


def market_table_1x2(timing: str, method: str):
    def forecast(history: pd.DataFrame, season: str) -> pd.DataFrame:
        ids = history.loc[history.season == season, "match_id"]
        odds = market_table().loc[ids, [f"avg_{timing}_{s}" for s in "hda"]]
        return pd.DataFrame(devig(odds.to_numpy(), method), index=odds.index, columns=PROB_COLS).dropna()
    return forecast


_oof_cache = {}  # keyed on the content of the visible history, so altered inputs always refit


def walk_forward(name: str, history: pd.DataFrame, seasons) -> pd.DataFrame:
    """A forecaster's genuine out-of-sample forecasts for each season (fit on earlier data only)."""
    parts = []
    for season in seasons:
        visible = history[history.season <= season]
        key = (name, season, int(pd.util.hash_pandas_object(visible, index=False).sum()))
        if key not in _oof_cache:
            _oof_cache[key] = FORECASTERS[name](visible, season)
        parts.append(_oof_cache[key])
    return pd.concat(parts)


def stack(market_name: str, model_names: list, first_train_season: str, anchored: bool = False):
    """Log-linear pool of a market with models, fit on earlier seasons' walk-forward forecasts.
    anchored=True fixes the market weight at 1 with no intercepts (b2-02), fitting model weights only."""
    def forecast(history: pd.DataFrame, season: str) -> pd.DataFrame:
        seasons = sorted(s for s in history.season.unique() if first_train_season <= s <= season)
        inputs = [walk_forward(n, history, seasons) for n in [market_name, *model_names]]
        common = inputs[0].index
        for frame in inputs[1:]:
            common = common.intersection(frame.index)
        season_of = history.set_index("match_id").season.loc[common]
        train, target = common[season_of < season], common[season_of == season]
        y = history.set_index("match_id").loc[train, "result_label"].map(LABELS).to_numpy()
        pool = LogLinearPool(use_market_weight=not anchored, use_intercepts=not anchored).fit(inputs[0].loc[train].to_numpy(), [f.loc[train].to_numpy() for f in inputs[1:]], y)
        w = pool.weights_
        print(f"stack {market_name}+{model_names} {season}: market {w['market']:.3f}, models "
              f"{[round(v, 3) for v in w['models']]}, n_train {len(train)}", flush=True)
        probs = pool.predict_proba(inputs[0].loc[target].to_numpy(), [f.loc[target].to_numpy() for f in inputs[1:]])
        return pd.DataFrame(probs, index=target, columns=PROB_COLS)
    return forecast


FORECASTERS = {"elo_lr": elo_lr()}
for _name, _columns in MARKETS.items():
    for _method in METHODS:
        FORECASTERS[f"{_name}_{_method}"] = market(_columns, _method)
for _timing, _label in [("pre", "preclosing"), ("close", "closing")]:
    FORECASTERS[f"ah_ou_poisson_{_timing}"] = ah_ou(_timing, fit_rho=False)
    FORECASTERS[f"ah_ou_dc_{_timing}"] = ah_ou(_timing, fit_rho=True)
    FORECASTERS[f"avgmkt_{_label}_proportional"] = market_table_1x2(_timing, "proportional")
FORECASTERS["stack_b365_market"] = stack("b365_preclosing_proportional", [], "2008-2009")
FORECASTERS["stack_b365_elo"] = stack("b365_preclosing_proportional", ["elo_lr"], "2008-2009")
# b2-03 ratings. Odds-Elo k/home chosen on 2008/09-2009/10 only (experiments/b2_tune_odds_elo.py,
# experiments/b2/results/b2-03-odds-elo-tuning.json); pi-ratings use the published lambda/gamma.
FORECASTERS["pi_lr"] = covariate_lr(pi_covariate)
FORECASTERS["odds_elo_lr"] = covariate_lr(odds_elo_covariate(k=120, home_advantage=0))
for _name in ["elo_lr", "pi_lr", "odds_elo_lr"]:
    FORECASTERS[f"anchored_b365_{_name}"] = stack("b365_preclosing_proportional", [_name], "2008-2009", anchored=True)

_squad_values = None
_value_cache = {}  # (team_id, date) -> squad value; depends only on Transfermarkt data, not outcomes


def squad_value_covariate(history: pd.DataFrame) -> pd.DataFrame:
    """log(home squad value / away squad value) from Transfermarkt data dated before the match."""
    global _squad_values
    if _squad_values is None:
        _squad_values = SquadValues()
        validate_club_codes(_squad_values.club_seasons, history.groupby("season").home_team_id.agg(set).to_dict())
    pairs = pd.concat([history[["home_team_id", "date"]].set_axis(["team_id", "date"], axis=1),
                       history[["away_team_id", "date"]].set_axis(["team_id", "date"], axis=1)]).drop_duplicates()
    todo = pairs[[(t, d) not in _value_cache for t, d in zip(pairs.team_id, pairs.date)]].reset_index(drop=True)
    if len(todo):
        values = _squad_values.squad_values(todo)
        _value_cache.update({(t, d): v for t, d, v in zip(todo.team_id, todo.date, values.value_eur)})
    home = np.array([_value_cache[(t, d)] for t, d in zip(history.home_team_id, history.date)], dtype=float)
    away = np.array([_value_cache[(t, d)] for t, d in zip(history.away_team_id, history.date)], dtype=float)
    if not (np.isfinite(home) & np.isfinite(away) & (home > 0) & (away > 0)).all():
        raise ValueError("Missing squad value for a match; nothing is imputed")
    return pd.DataFrame({"log_value_ratio": np.log(home / away)}, index=history.match_id)


def combined(*covariates):
    def covariate(history: pd.DataFrame) -> pd.DataFrame:
        return pd.concat([c(history) for c in covariates], axis=1)
    return covariate


# b2-04 squad market value (Transfermarkt), alone and with the b2-03 default rating.
FORECASTERS["value_lr"] = covariate_lr(squad_value_covariate)
FORECASTERS["odds_elo_value_lr"] = covariate_lr(combined(odds_elo_covariate(k=120, home_advantage=0), squad_value_covariate))
FORECASTERS["anchored_b365_odds_elo_value_lr"] = stack("b365_preclosing_proportional", ["odds_elo_value_lr"], "2008-2009", anchored=True)


def xg_elo_covariate(k: float, home_advantage: float):
    def covariate(history: pd.DataFrame) -> pd.DataFrame:
        return xg_elo(history, k, home_advantage)[["xg_elo_diff"]]
    return covariate


XG_TRAIN_FROM = "2015-2016"  # Understat xG starts 2014/15, which serves as the rating warm-up
# b2-05 xG. xG-Elo k=20 tuned on 2016/17 and home 46.2 set from 2014/15-2015/16 xG
# (experiments/b2_tune_xg_elo.py, experiments/b2/results/b2-05-xg-elo-tuning.json). The odds-Elo
# reference is retrained on the same window so the comparison isolates what xG adds.
FORECASTERS["odds_elo_lr_from_2015"] = covariate_lr(odds_elo_covariate(k=120, home_advantage=0), XG_TRAIN_FROM)
FORECASTERS["xg_elo_lr"] = covariate_lr(xg_elo_covariate(k=20, home_advantage=46.2), XG_TRAIN_FROM)
FORECASTERS["odds_xg_elo_lr"] = covariate_lr(combined(odds_elo_covariate(k=120, home_advantage=0),
                                                      xg_elo_covariate(k=20, home_advantage=46.2)), XG_TRAIN_FROM)
FORECASTERS["anchored_b365_odds_xg_elo_lr"] = stack("b365_preclosing_proportional", ["odds_xg_elo_lr"], "2016-2017", anchored=True)

# b2-06 learner swap on the production 61 pre-lineup features (experiments/b2_learners.py).
for _name, _fit in LEARNERS.items():
    FORECASTERS[_name] = learner(_fit)
# b2-07 odds-derived Elo (b2-03 settings) in the production recipe.
FORECASTERS["gbdt_odds_elo_swap"] = learner(gbdt_ensemble, odds_elo_covariate(k=120, home_advantage=0), RESULT_ELO)
FORECASTERS["gbdt_odds_elo_plus"] = learner(gbdt_ensemble, odds_elo_covariate(k=120, home_advantage=0))
FORECASTERS["odds_elo_lr_from_2020"] = covariate_lr(odds_elo_covariate(k=120, home_advantage=0), "2020-2021")


def score_matrix_lr(covariate, inflate: bool, min_train_season="2007-2008"):
    """Home and away goals as Poisson GLMs on a covariate (b2-08); with inflate, the diagonal
    inflation is fitted by 1X2 likelihood on the same training seasons, bounded to [-0.5, 1]."""
    def forecast(history: pd.DataFrame, season: str) -> pd.DataFrame:
        x = covariate(history)
        observed = history.set_index("match_id")
        train = observed[(observed.season < season) & (observed.season >= min_train_season)]
        target = observed[observed.season == season]
        rates = {}
        for side in ["home_goals", "away_goals"]:
            model = make_pipeline(StandardScaler(), PoissonRegressor(alpha=0.0, max_iter=1000))
            model.fit(x.loc[train.index], train[side])
            rates[side] = (model.predict(x.loc[train.index]), model.predict(x.loc[target.index]))
        inflation = 0.0
        if inflate:
            y = train.result_label.map(LABELS).to_numpy()
            nll = lambda d: log_loss_per_match(score_matrix_1x2(rates["home_goals"][0], rates["away_goals"][0], d), y).mean()
            inflation = minimize_scalar(nll, bounds=(-0.5, 1.0), method="bounded").x
            print(f"score matrix {season}: diagonal inflation {inflation:+.3f}", flush=True)
        probs = score_matrix_1x2(rates["home_goals"][1], rates["away_goals"][1], inflation)
        return pd.DataFrame(probs, index=target.index, columns=PROB_COLS)
    return forecast


# b2-08 score-matrix draw model on the odds-derived Elo.
FORECASTERS["odds_elo_poisson"] = score_matrix_lr(odds_elo_covariate(k=120, home_advantage=0), inflate=False)
FORECASTERS["odds_elo_poisson_diag"] = score_matrix_lr(odds_elo_covariate(k=120, home_advantage=0), inflate=True)

# b2-10 match importance and the no-crowd period, added to the default score model.
FORECASTERS["odds_elo_poisson_no_crowd"] = score_matrix_lr(
    combined(odds_elo_covariate(k=120, home_advantage=0), no_crowd_covariate), inflate=True)
FORECASTERS["odds_elo_poisson_importance"] = score_matrix_lr(
    combined(odds_elo_covariate(k=120, home_advantage=0), importance_covariate), inflate=True)

# b2-11 low-expectation context checks on the default score model.
_ODDS_ELO = odds_elo_covariate(k=120, home_advantage=0)
FORECASTERS["odds_elo_poisson_rest"] = score_matrix_lr(combined(_ODDS_ELO, rest_covariate), inflate=True)
FORECASTERS["odds_elo_poisson_referee"] = score_matrix_lr(combined(_ODDS_ELO, referee_covariate), inflate=True)
# b2-11b weather exists from 2020/21, so both sides train from 2020/21.
FORECASTERS["odds_elo_poisson_from_2020"] = score_matrix_lr(_ODDS_ELO, inflate=True, min_train_season="2020-2021")
FORECASTERS["odds_elo_poisson_weather"] = score_matrix_lr(combined(_ODDS_ELO, weather_covariate), inflate=True,
                                                          min_train_season="2020-2021")
# b2-12 fitted player ratings: out-of-sample ratings start in 2021/22, so both sides train from 2021/22.
FORECASTERS["odds_elo_poisson_from_2021"] = score_matrix_lr(_ODDS_ELO, inflate=True, min_train_season="2021-2022")
for _kind in ["confirmed", "expected"]:
    FORECASTERS[f"odds_elo_poisson_players_{_kind}"] = score_matrix_lr(
        combined(_ODDS_ELO, player_rating_covariate(_kind)), inflate=True, min_train_season="2021-2022")

# b2-13 8-dimensional autoencoder (and PCA control) of the 61 features plus odds Elo; trains from 2020/21.
for _name, _reduce in [("ae", autoencoder()), ("pca", pca)]:
    FORECASTERS[f"{_name}_lr"] = covariate_lr(latent_covariate(_reduce, _ODDS_ELO), "2020-2021")
    FORECASTERS[f"odds_elo_poisson_{_name}"] = score_matrix_lr(
        combined(_ODDS_ELO, latent_covariate(_reduce, _ODDS_ELO)), inflate=True, min_train_season="2020-2021")
# b2-13b autoencoder variants: latent size, dropout and batch norm, in the same score model.
for _name, _reduce in [("ae2", autoencoder(latent_dim=2)), ("ae4", autoencoder(latent_dim=4)),
                       ("ae16", autoencoder(latent_dim=16)), ("ae8_dropout", autoencoder(dropout=0.2)),
                       ("ae8_batchnorm", autoencoder(batch_norm=True)),
                       ("ae8_dropout_batchnorm", autoencoder(dropout=0.2, batch_norm=True))]:
    FORECASTERS[f"odds_elo_poisson_{_name}"] = score_matrix_lr(
        combined(_ODDS_ELO, latent_covariate(_reduce, _ODDS_ELO)), inflate=True, min_train_season="2020-2021")

# b2-14 TabNet (experiments/b2_tabnet.py). On the 61 features, on the 61 plus odds Elo (one setting
# changed per variant), and on Elo alone (odds Elo + the elo_lr goal-margin Elo) from 2020/21 and 2007/08.
FORECASTERS["tabnet"] = learner(tabnet())
for _name, _fit in [("", tabnet()), ("_wide", tabnet(n_d=32, n_a=32, n_steps=5, gamma=1.5)),
                    ("_sparse", tabnet(lambda_sparse=1e-2)), ("_entmax", tabnet(mask_type="entmax")),
                    ("_pretrain", tabnet(pretrain=True)), ("_5seeds", tabnet(seeds=range(5)))]:
    FORECASTERS[f"tabnet_odds_elo{_name}"] = learner(_fit, _ODDS_ELO)


def goal_elo_covariate(history: pd.DataFrame) -> pd.DataFrame:
    return elo_features(history, 20, 90)[["elo_diff"]]


for _name, _start in [("tabnet_elo_from_2020", "2020-2021"), ("tabnet_elo", "2007-2008")]:
    FORECASTERS[_name] = covariate_learner(tabnet(), combined(_ODDS_ELO, goal_elo_covariate), _start)

# b2-15 redundant features removed (47 of the 61), then TabNet (5-seed mean, the best b2-14 setting) on
# the 47 plus odds Elo, or on an autoencoder / PCA code of them next to odds Elo; and the b2-13 network
# on the 47 inside the score model. Codes cover 2020/21+, so everything trains from 2020/21.
_TABNET_5 = tabnet(seeds=range(5))
FORECASTERS["tabnet_dedup_odds_elo_5seeds"] = learner(_TABNET_5, _ODDS_ELO, REDUNDANT_FEATURES)
for _name, _reduce in [("ae2", autoencoder(latent_dim=2)), ("ae4", autoencoder(latent_dim=4)),
                       ("ae8", autoencoder()), ("pca8", pca)]:
    FORECASTERS[f"tabnet_{_name}_dedup_5seeds"] = covariate_learner(
        _TABNET_5, combined(_ODDS_ELO, latent_covariate(_reduce, _ODDS_ELO, REDUNDANT_FEATURES)), "2020-2021")
for _name, _reduce in [("ae2", autoencoder(latent_dim=2)), ("ae8", autoencoder())]:
    FORECASTERS[f"odds_elo_poisson_{_name}_dedup"] = score_matrix_lr(
        combined(_ODDS_ELO, latent_covariate(_reduce, _ODDS_ELO, REDUNDANT_FEATURES)), inflate=True,
        min_train_season="2020-2021")

# b2-16 Football-Data match statistics from 2005/06 (experiments/b2_match_stats.py): 10-match rolling
# form (goals, shots, shots on target, corners, for and against) and a shots-on-target Elo (k 40,
# home 0, chosen on 2008/09-2009/10 by experiments/b2_tune_sot_elo.py), all training from 2007/08.
_SOT_ELO = sot_elo_covariate(k=40, home_advantage=0)
FORECASTERS["odds_elo_poisson_form"] = score_matrix_lr(combined(_ODDS_ELO, form_covariate), inflate=True)
FORECASTERS["odds_elo_poisson_sot_elo"] = score_matrix_lr(combined(_ODDS_ELO, _SOT_ELO), inflate=True)
FORECASTERS["form_poisson"] = score_matrix_lr(form_covariate, inflate=True)
FORECASTERS["sot_elo_poisson"] = score_matrix_lr(_SOT_ELO, inflate=True)
FORECASTERS["tabnet_elo_5seeds"] = covariate_learner(_TABNET_5, combined(_ODDS_ELO, goal_elo_covariate), "2007-2008")
FORECASTERS["tabnet_elo_stats_5seeds"] = covariate_learner(
    _TABNET_5, combined(_ODDS_ELO, goal_elo_covariate, _SOT_ELO, form_covariate), "2007-2008")

# b2-17 FotMob team xG and xGOT as Elo ratings (experiments/b2_fotmob.py). FotMob shots start in 2020/21
# (rating warm-up), settings chosen on 2021/22 by experiments/b2_tune_fotmob_elo.py (xG k 40, xGOT k 20,
# home 0), so every model here trains from 2021/22, including the production-recipe reference.
FM_TRAIN_FROM = "2021-2022"
_FM_XG = fotmob_elo_covariate("xg", k=40, home_advantage=0)
_FM_XGOT = fotmob_elo_covariate("xgot", k=20, home_advantage=0)
FORECASTERS["odds_sot_elo_poisson_from_2021"] = score_matrix_lr(combined(_ODDS_ELO, _SOT_ELO), inflate=True,
                                                                min_train_season=FM_TRAIN_FROM)
FORECASTERS["odds_sot_fm_xg_elo_poisson"] = score_matrix_lr(combined(_ODDS_ELO, _SOT_ELO, _FM_XG), inflate=True,
                                                            min_train_season=FM_TRAIN_FROM)
FORECASTERS["odds_sot_fm_xgot_elo_poisson"] = score_matrix_lr(combined(_ODDS_ELO, _SOT_ELO, _FM_XGOT), inflate=True,
                                                              min_train_season=FM_TRAIN_FROM)
FORECASTERS["fm_xg_elo_poisson"] = score_matrix_lr(_FM_XG, inflate=True, min_train_season=FM_TRAIN_FROM)
FORECASTERS["fm_xgot_elo_poisson"] = score_matrix_lr(_FM_XGOT, inflate=True, min_train_season=FM_TRAIN_FROM)

# b2-18 combinations of the odds Elo, the shots-on-target Elo and the FotMob ratings (designed after b2-17's
# results were seen; see the spec). All train from 2021/22 except the pools, which reuse two registered models.


def composite_elo_covariate(k: float, home_advantage: float):
    """One Elo whose per-match target is the equal-weight mean of the available expected scores: pre-closing
    odds (p_home + p_draw/2), home share of shots on target, and FotMob xG- and xGOT-implied expected scores."""
    def covariate(history: pd.DataFrame) -> pd.DataFrame:
        part = history[history.season >= FM_FIRST_SEASON]
        odds = b365_preclosing_probs(part)
        parts = [(odds.p_home + 0.5 * odds.p_draw).rename("odds")]
        sot = match_stats().reindex(part.match_id)
        total = sot.home_sot + sot.away_sot
        parts.append(pd.Series(np.where(total > 0, sot.home_sot / total.where(total > 0, 1), 0.5), index=sot.index, name="sot"))
        values = fotmob_xg().reindex(part.match_id)
        for kind in ["xg", "xgot"]:
            ok = values[f"home_{kind}"].notna() & values[f"away_{kind}"].notna()
            parts.append(pd.Series({m: xg_expected_score(h, a) for m, h, a in zip(
                values.index[ok], values[f"home_{kind}"][ok], values[f"away_{kind}"][ok])}, name=kind, dtype=float))
        target = pd.concat(parts, axis=1).mean(axis=1, skipna=True).dropna().to_dict()
        return target_elo(part, target, k, home_advantage).rename(columns={"elo_diff": "composite_elo_diff"})
    return covariate


def rating_mean_covariate(*covariates):
    """Equal-weight mean of rating differences, each divided by its standard deviation over the rows before the
    latest season in the history (the target season), so no target-season value sets the scale."""
    def covariate(history: pd.DataFrame) -> pd.DataFrame:
        x = combined(*covariates)(history)
        latest = history.season.max()
        before = history.match_id[(history.season < latest) & (history.season >= FM_TRAIN_FROM)]
        scaled = x / x.loc[x.index.intersection(before)].std()
        return scaled.mean(axis=1, skipna=False).rename("rating_mean").to_frame()
    return covariate


def pool(a: str, b: str, geometric: bool):
    """Equal-weight pool of two registered forecasters: arithmetic, or normalised geometric mean."""
    def forecast(history: pd.DataFrame, season: str) -> pd.DataFrame:
        p, q = FORECASTERS[a](history, season), FORECASTERS[b](history, season)
        p, q = p.loc[p.index.intersection(q.index)], q.loc[p.index.intersection(q.index)]
        out = np.sqrt(p * q) if geometric else (p + q) / 2
        return out.div(out.sum(axis=1), axis=0)
    return forecast


_FM_NPXG = fotmob_elo_covariate("npxg", k=40, home_advantage=0)  # b2-17 xG settings, not re-tuned
FORECASTERS["composite_elo_poisson"] = score_matrix_lr(composite_elo_covariate(k=40, home_advantage=0), inflate=True,
                                                       min_train_season=FM_TRAIN_FROM)
FORECASTERS["rating_mean_poisson"] = score_matrix_lr(rating_mean_covariate(_ODDS_ELO, _SOT_ELO, _FM_XG), inflate=True,
                                                     min_train_season=FM_TRAIN_FROM)
FORECASTERS["odds_sot_fm_npxg_elo_poisson"] = score_matrix_lr(combined(_ODDS_ELO, _SOT_ELO, _FM_NPXG), inflate=True,
                                                              min_train_season=FM_TRAIN_FROM)
FORECASTERS["fm_npxg_elo_poisson"] = score_matrix_lr(_FM_NPXG, inflate=True, min_train_season=FM_TRAIN_FROM)
FORECASTERS["pool_linear_production_fm_xg"] = pool("odds_elo_poisson_sot_elo", "fm_xg_elo_poisson", geometric=False)
FORECASTERS["pool_geometric_production_fm_xg"] = pool("odds_elo_poisson_sot_elo", "fm_xg_elo_poisson", geometric=True)


# b2-19 committees and bagging ("random forest" style averaging, user request after b2-18). Equal weights only.
COMMITTEE = ["odds_elo_poisson_sot_elo", "odds_sot_fm_xg_elo_poisson", "odds_sot_fm_xgot_elo_poisson",
             "fm_xg_elo_poisson", "fm_xgot_elo_poisson", "composite_elo_poisson", "rating_mean_poisson"]


def pool_many(names: list, geometric: bool):
    """Equal-weight pool of registered forecasters (arithmetic, or normalised geometric mean)."""
    def forecast(history: pd.DataFrame, season: str) -> pd.DataFrame:
        parts = [FORECASTERS[n](history, season) for n in names]
        common = parts[0].index
        for p in parts[1:]:
            common = common.intersection(p.index)
        stack = np.stack([p.loc[common].to_numpy() for p in parts])
        out = np.exp(np.log(stack).mean(axis=0)) if geometric else stack.mean(axis=0)
        return pd.DataFrame(out / out.sum(axis=1, keepdims=True), index=common, columns=PROB_COLS)
    return forecast


def bagged_score_matrix_lr(covariate, bags: int = 50, seed: int = 0, min_train_season="2007-2008"):
    """The score model (Poisson GLMs + fitted diagonal inflation) refit on `bags` bootstrap resamples of the
    training matches (drawn with replacement, fixed seed); the target forecasts are averaged."""
    def forecast(history: pd.DataFrame, season: str) -> pd.DataFrame:
        x = covariate(history)
        observed = history.set_index("match_id")
        train = observed[(observed.season < season) & (observed.season >= min_train_season)]
        target = observed[observed.season == season]
        rng = np.random.default_rng(seed)
        total = np.zeros((len(target), 3))
        for _ in range(bags):
            rows = train.index[rng.integers(0, len(train), len(train))]
            rates = {}
            for side in ["home_goals", "away_goals"]:
                model = make_pipeline(StandardScaler(), PoissonRegressor(alpha=0.0, max_iter=1000))
                model.fit(x.loc[rows], train.loc[rows, side])
                rates[side] = (model.predict(x.loc[rows]), model.predict(x.loc[target.index]))
            y = train.loc[rows].result_label.map(LABELS).to_numpy()
            nll = lambda d: log_loss_per_match(score_matrix_1x2(rates["home_goals"][0], rates["away_goals"][0], d), y).mean()
            inflation = minimize_scalar(nll, bounds=(-0.5, 1.0), method="bounded").x
            total += score_matrix_1x2(rates["home_goals"][1], rates["away_goals"][1], inflation)
        return pd.DataFrame(total / bags, index=target.index, columns=PROB_COLS)
    return forecast


FORECASTERS["committee_linear"] = pool_many(COMMITTEE, geometric=False)
FORECASTERS["committee_geometric"] = pool_many(COMMITTEE, geometric=True)
FORECASTERS["bagged_production_50"] = bagged_score_matrix_lr(combined(_ODDS_ELO, _SOT_ELO))


# b2-20 FotMob context (experiments/b2_fotmob_context.py): congestion across all competitions, manager tenure
# and an expected-XI rating, each added to the production covariates; all trained from 2017/18 (warm-up 2016/17).
CONTEXT_TRAIN_FROM = "2017-2018"
_PRODUCTION = combined(_ODDS_ELO, _SOT_ELO)
FORECASTERS["odds_sot_elo_poisson_from_2017"] = score_matrix_lr(_PRODUCTION, inflate=True, min_train_season=CONTEXT_TRAIN_FROM)
FORECASTERS["odds_sot_congestion_poisson"] = score_matrix_lr(combined(_PRODUCTION, congestion_covariate), inflate=True,
                                                             min_train_season=CONTEXT_TRAIN_FROM)
FORECASTERS["odds_sot_manager_poisson"] = score_matrix_lr(combined(_PRODUCTION, manager_covariate), inflate=True,
                                                          min_train_season=CONTEXT_TRAIN_FROM)
FORECASTERS["odds_sot_xi_rating_poisson"] = score_matrix_lr(combined(_PRODUCTION, xi_rating_covariate), inflate=True,
                                                            min_train_season=CONTEXT_TRAIN_FROM)
FORECASTERS["odds_sot_all_context_poisson"] = score_matrix_lr(
    combined(_PRODUCTION, congestion_covariate, manager_covariate, xi_rating_covariate), inflate=True,
    min_train_season=CONTEXT_TRAIN_FROM)
