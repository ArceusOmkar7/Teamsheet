"""Train sourced, appearance-conditional player projections and reproduce inference.

Inputs: validated Understat observations joined to eligible player-feature match dates.
Outputs: separate player_projection.joblib + chronological evaluation JSON.
Decision: no SOT, cards, demographics, injury or nonappearance imputation. The
contribution index is an engineered target, not FPL points: minutes/90 + 4*goals
+ 3*assists + .2*shots + .5*key_passes. Predictions are conditional on appearing.
Run: python -m src.models.player_projection
"""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier, LGBMRegressor
from sklearn.metrics import mean_absolute_error, brier_score_loss

from src.features.player_features import ROLE_MAPPING
from src.utils.config import MODELS_DIR, PROCESSED_DIR

ARTIFACT = "player_projection.joblib"
RAW_COLUMNS = ["minutes_played", "starts", "goals", "assists", "xg", "xa", "shots", "key_passes"]
FEATURES = [f"mean_{c}" for c in RAW_COLUMNS] + ["last_minutes"]
TARGETS = ["impact", "minutes", "goal_involvement"]
NOTE = ("These estimates assume the player plays. They do not predict selection or injuries. "
        "The model predicts a custom contribution index: minutes/90 + 4×goals + 3×assists + 0.2×shots + 0.5×key passes. "
        "The score does not represent FPL points.")


def load_observations(processed_dir=PROCESSED_DIR):
    stats = pd.read_csv(processed_dir / "player_match_stats.csv")
    dates = pd.read_csv(processed_dir / "player_features.csv",
                        usecols=["player_match_id", "date", "season", "match_id"])
    # The inner join excludes quarantined matches with no validated match metadata.
    data = stats.drop(columns="match_id").merge(dates, on="player_match_id", validate="one_to_one")
    if data.duplicated(["player_id", "date"]).any():
        raise ValueError("Ambiguous same-date player appearances")
    values = data[RAW_COLUMNS].to_numpy(float)
    if not np.isfinite(values).all() or (values < 0).any() or not data.minutes_played.between(1, 90).all():
        raise ValueError("Missing/invalid sourced player observations")
    data["impact"] = (data.minutes_played / 90 + 4 * data.goals + 3 * data.assists
                      + .2 * data.shots + .5 * data.key_passes)
    data["minutes"] = data.minutes_played
    data["goal_involvement"] = ((data.goals + data.assists) > 0).astype(int)
    return data.sort_values(["player_id", "date"]).reset_index(drop=True)


def training_rows(data):
    """Every rolling value uses earlier dates only; first appearances are excluded."""
    data = data.sort_values(["player_id", "date"]).copy()
    if data.duplicated(["player_id", "date"]).any():
        raise ValueError("Ambiguous same-date player appearances")
    grouped = data.groupby("player_id", sort=False)
    for col in RAW_COLUMNS + TARGETS:
        data[f"mean_{col}"] = grouped[col].transform(lambda s: s.shift().rolling(5, min_periods=1).mean())
    data["last_minutes"] = grouped.minutes_played.shift()
    data["history_date"] = grouped.date.shift()
    return data.dropna(subset=FEATURES + ["history_date"]).copy()


def feature_row(history):
    """Same five-observation means as training, now including the latest past match."""
    recent = history.sort_values("date").tail(5)
    return {**{f"mean_{c}": float(recent[c].mean()) for c in RAW_COLUMNS},
            "last_minutes": float(recent.iloc[-1].minutes_played)}


def _predict(model, frame, task):
    if model is None:
        return frame[f"mean_{task}"].to_numpy(float)
    return model.predict_proba(frame[FEATURES])[:, 1] if task == "goal_involvement" else model.predict(frame[FEATURES])


def _metric(y, pred, task):
    if task == "goal_involvement":
        return float(brier_score_loss(y, np.clip(pred, 0, 1)))
    return float(mean_absolute_error(y, np.clip(pred, 0, 90) if task == "minutes" else pred))


def train(processed_dir=PROCESSED_DIR, models_dir=MODELS_DIR):
    data = load_observations(processed_dir)
    rows = training_rows(data)
    splits = {"train": rows[rows.season.isin(["2020-2021", "2021-2022", "2022-2023", "2023-2024"])],
              "validation": rows[rows.season.eq("2024-2025")],
              "retrospective": rows[rows.season.eq("2025-2026")]}
    if any(frame.empty for frame in splits.values()):
        raise ValueError("Chronological player evaluation split is empty")
    train_df, val_df = splits["train"], splits["validation"]
    models, metrics = {}, {}
    for task in TARGETS:
        cls = LGBMClassifier if task == "goal_involvement" else LGBMRegressor
        model = cls(n_estimators=120, learning_rate=.03, max_depth=3, num_leaves=7,
                    min_child_samples=80, reg_lambda=5, random_state=42, n_jobs=2, verbosity=-1)
        model.fit(train_df[FEATURES], train_df[task])
        candidate_score = _metric(val_df[task], _predict(model, val_df, task), task)
        baseline_score = _metric(val_df[task], _predict(None, val_df, task), task)
        selected = model if candidate_score < baseline_score else None
        models[task] = selected
        metrics[task] = {"metric": "brier" if task == "goal_involvement" else "mae",
                         "selected": "lightgbm" if selected is not None else "rolling_mean",
                         "validation_candidate": candidate_score, "validation_rolling_mean": baseline_score}
        for name, frame in splits.items():
            if name == "train":
                continue
            metrics[task][name] = {"selected": _metric(frame[task], _predict(selected, frame, task), task),
                                   "rolling_mean": _metric(frame[task], _predict(None, frame, task), task)}
    # Persist the exact evaluated weights; no post-evaluation refit.
    report = {"generated_at_utc": datetime.now(timezone.utc).isoformat(), "features": FEATURES,
              "condition": "appearance_only", "note": NOTE, "metrics": metrics,
              "split_rows": {key: len(frame) for key, frame in splits.items()},
              "fit_through": str(train_df.date.max()),
              "limitations": ["Only appearances observed; no nonappearance/selection or injury model.",
                              "2025/26 is retrospective, not a fresh confirmatory evaluation.",
                              "Metrics score appearance rows, not selection of the displayed eleven."],
              "data_sha256": {name: hashlib.sha256((processed_dir / name).read_bytes()).hexdigest()
                              for name in ["player_match_stats.csv", "player_features.csv"]}}
    models_dir = Path(models_dir)
    models_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump({"models": models, "report": report}, models_dir / ARTIFACT)
    report["artifact_sha256"] = hashlib.sha256((models_dir / ARTIFACT).read_bytes()).hexdigest()
    (models_dir / "player_projection_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return report


class PlayerProjector:
    def __init__(self, models_dir=MODELS_DIR, processed_dir=PROCESSED_DIR):
        bundle = joblib.load(Path(models_dir) / ARTIFACT)
        if bundle["report"]["features"] != FEATURES or bundle["report"]["condition"] != "appearance_only":
            raise ValueError("Unsupported player projection contract")
        self.models = bundle["models"]
        self.report = bundle["report"]
        self.observations = load_observations(processed_dir)

    def predict(self, player_ids, as_of):
        cutoff = pd.Timestamp(as_of).strftime("%Y-%m-%d")
        history = self.observations[self.observations.date.lt(cutoff)
                                    & self.observations.player_id.isin(player_ids)]
        records = []
        for pid, past in history.groupby("player_id", sort=True):
            past = past.sort_values("date")
            # Do not resurrect a player's long-expired form.
            if (pd.Timestamp(cutoff) - pd.Timestamp(past.iloc[-1].date)).days > 200:
                continue
            recent = past.tail(5)
            row = feature_row(past)
            row.update({f"mean_{task}": float(recent[task].mean()) for task in TARGETS})
            position, role = ROLE_MAPPING.get(str(past.iloc[-1].position), (None, None))
            if role is None:
                continue
            records.append({"player_id": pid, "role_group": role, "position_group": position,
                            "history_as_of": str(past.iloc[-1].date), **row})
        frame = pd.DataFrame(records)
        if frame.empty:
            return frame
        frame["pred_perf"] = np.maximum(0, _predict(self.models["impact"], frame, "impact"))
        frame["pred_mins"] = np.clip(_predict(self.models["minutes"], frame, "minutes"), 0, 90)
        frame["pred_gi_pct"] = 100 * np.clip(_predict(self.models["goal_involvement"], frame, "goal_involvement"), 0, 1)
        return frame


if __name__ == "__main__":
    train()
