"""FotMob pre-match selection probabilities, including past-known squad absences.

Fit once with ``python -m src.models.player_selection``. No current-match lineup,
retrospective career spell, or undated injury information is a predictor.
"""
import hashlib
import json
from collections import defaultdict, deque
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier, LGBMRegressor
from sklearn.metrics import log_loss, mean_absolute_error

from src.utils.config import RAW_DIR, MODELS_DIR
from src.features.expected_xi import select_expected_xi
from src.models.player_eligibility import Eligibility, position_role
from src.models.player_projection import PlayerProjector, RAW_COLUMNS, TARGETS, _predict

FOTMOB_DIR = RAW_DIR / "fotmob"
ARTIFACT = "player_selection.joblib"
WINDOW_DAYS = 200
FEATURES = ["start_last", "start_5", "start_10", "appear_last", "appear_5",
            "bench_5", "minutes_5", "days_since_squad", "days_since_start",
            "team_games_known", "is_gk", "is_def", "is_mid", "is_forward",
            "rest_days", "impact_mean", "gi_mean", "start_minutes", "sub_minutes"]
NOTE = ("FotMob selection estimates use earlier league lineups, including unused substitutes and absences. "
        "Minutes, contribution and goal involvement include the chance of not playing. "
        "The contribution index is not FPL points. Current squads and recorded absences are checked "
        "against dated FotMob captures. New arrivals and unrecorded absences remain uncertain; "
        "this is a predicted XI, not a confirmed lineup.")


def load_events(directory=FOTMOB_DIR):
    directory = Path(directory)
    matches = pd.read_csv(directory / "fotmob_matches.csv")
    # 2020+ has consistent minutes coverage; earlier incomplete seasons are excluded.
    matches = matches[matches.season.ge(2020)].copy()
    matches["date"] = pd.to_datetime(matches.kickoff_utc, utc=True).dt.strftime("%Y-%m-%d")
    lineup = pd.read_csv(directory / "fotmob_lineups.csv")
    lineup = lineup[lineup.role.isin(["starter", "sub"]) & lineup.person_id.gt(0)].copy()
    stats = pd.read_csv(directory / "fotmob_player_match_stats.csv",
                        usecols=["match_id", "team_id", "person_id", "minutes_played",
                                 "goals", "assists", "total_shots", "chances_created"])
    keys = ["match_id", "team_id", "person_id"]
    stats = stats[stats.person_id.gt(0)]
    if lineup.duplicated(keys).any() or stats.duplicated(keys).any():
        raise ValueError("Duplicate FotMob player-match observations")
    events = lineup.merge(matches[["match_id", "date", "season"]], on="match_id", validate="many_to_one")
    events = events.merge(stats, on=keys, how="left", validate="one_to_one")
    events["person_id"] = events.person_id.astype(int)
    events["start"] = events.role.eq("starter").astype(int)
    # Substitution events identify appearances even where measured minutes are unavailable.
    events["appear"] = (events.start.eq(1) | events.minutes_played.gt(0)
                        | events.sub_in_minute.notna()).astype(int)
    events["status"] = np.where(events.start.eq(1), 2, events.appear)
    events["impact"] = (events.minutes_played / 90 + 4 * events.goals + 3 * events.assists
                        + .2 * events.total_shots + .5 * events.chances_created)
    events["gi"] = np.where(events.goals.notna() & events.assists.notna(),
                             (events.goals + events.assists).gt(0).astype(float), np.nan)
    return events.sort_values(["date", "match_id", "team_id", "person_id"])


class History:
    def __init__(self):
        self.players = {}
        self.team_pools = defaultdict(set)
        self.team_dates = {}

    def pool(self, team, date):
        result = []
        for pid in sorted(self.team_pools[team]):
            p = self.players[pid]
            age = (pd.Timestamp(date) - pd.Timestamp(p["seen"])).days
            if age > WINDOW_DAYS:
                continue
            h = list(p["history"])
            last5, last10 = h[-5:], h[-10:]
            mean = lambda rows, key: float(np.mean([r[key] for r in rows]))
            observed = lambda key, status=None: [r[key] for r in h if np.isfinite(r[key])
                                                and (status is None or r["status"] == status)]
            avg = lambda vals: float(np.mean(vals[-5:])) if vals else np.nan
            role = p["position"]
            result.append({"person_id": pid, "player_id": f"FM_{pid}", "name": p["name"],
                           "role_group": {0: "GK", 1: "CB", 2: "CM", 3: "ST"}.get(role, "CM"),
                           "history_as_of": p["history_date"], "start_last": h[-1]["start"],
                           "start_5": mean(last5, "start"), "start_10": mean(last10, "start"),
                           "appear_last": h[-1]["appear"], "appear_5": mean(last5, "appear"),
                           "bench_5": mean(last5, "bench"), "minutes_5": avg([r["minutes"] for r in last5 if np.isfinite(r["minutes"])]),
                           "days_since_squad": age,
                           "days_since_start": min(365, (pd.Timestamp(date) - pd.Timestamp(p["last_start"])).days) if p["last_start"] else 365,
                           "team_games_known": min(38, p["games"]),
                           "is_gk": int(role == 0), "is_def": int(role == 1),
                           "is_mid": int(role == 2), "is_forward": int(role == 3),
                           "rest_days": min(30, (pd.Timestamp(date) - pd.Timestamp(self.team_dates[team])).days),
                           "impact_mean": avg(observed("impact")), "gi_mean": avg(observed("gi")),
                           "start_minutes": avg(observed("minutes", 2)),
                           "sub_minutes": avg(observed("minutes", 1))})
        return pd.DataFrame(result)

    def update(self, group):
        team, date = int(group.iloc[0].team_id), group.iloc[0].date
        current = {int(r.person_id): r for r in group.itertuples()}
        for pid, row in current.items():
            previous = self.players.get(pid)
            if previous is not None and previous["team"] != team:
                self.team_pools[previous["team"]].discard(pid)
            if previous is None or previous["team"] != team:
                self.players[pid] = {"team": team, "history": deque(maxlen=38), "games": 0, "last_start": None}
            p = self.players[pid]
            p.update(seen=date, name=row.name, position=row.usual_position_id)
            self.team_pools[team].add(pid)
        for pid in self.team_pools[team]:
            p, row = self.players[pid], current.get(pid)
            if row is None:
                record = dict(start=0, appear=0, bench=0, status=0, minutes=0., impact=np.nan, gi=np.nan)
            else:
                record = dict(start=int(row.start), appear=int(row.appear), bench=int(row.role == "sub"),
                              status=int(row.status), minutes=float(row.minutes_played) if row.appear else 0.,
                              impact=float(row.impact), gi=float(row.gi))
                if row.start:
                    p["last_start"] = date
            p["history"].append(record)
            p["history_date"] = date
            p["games"] += 1
        self.team_dates[team] = date


def build_rows(events, cutoff=None):
    state, chunks, coverage = History(), [], []
    # All same-date features are built before observing any same-date result.
    for date, day in events.groupby("date", sort=True):
        if cutoff is not None and date >= cutoff:
            break
        groups = list(day.groupby(["match_id", "team_id"], sort=True))
        for (match, team), group in groups:
            if int(group.start.sum()) != 11:
                raise ValueError(f"Incomplete starting XI: {match}/{team}")
            frame = state.pool(int(team), date)
            known = set(frame.person_id) if not frame.empty else set()
            coverage.append({"season": int(group.iloc[0].season), "starters": 11,
                             "known_starters": int(group.loc[group.person_id.isin(known), "start"].sum())})
            if frame.empty:
                continue
            target = group.set_index("person_id")
            for key in ["status", "minutes_played", "impact", "gi"]:
                frame[key] = frame.person_id.map(target[key])
            absent = ~frame.person_id.isin(target.index)
            frame.loc[absent, ["status", "minutes_played"]] = 0
            unused = frame.status.eq(0)
            frame.loc[unused, "minutes_played"] = 0
            frame["date"], frame["season"], frame["match_id"], frame["team_id"] = date, int(group.iloc[0].season), match, team
            chunks.append(frame)
        for _, group in groups:
            state.update(group)
    return pd.concat(chunks, ignore_index=True) if chunks else pd.DataFrame(), state, pd.DataFrame(coverage)


def baseline(frame):
    start = frame.start_5.to_numpy(float)
    appear = np.maximum(start, frame.appear_5.to_numpy(float))
    probs = np.column_stack([1 - appear, appear - start, start])
    probs = np.clip(probs, .01, .99)
    return probs / probs.sum(axis=1, keepdims=True)


def probabilities(model, frame):
    return baseline(frame) if model is None else model.predict_proba(frame[FEATURES])


def evaluate(frame, probs):
    y = frame.status.to_numpy(int)
    scored = frame.copy()
    scored["p_start"], scored["p_appear"] = probs[:, 2], probs[:, 1:].sum(axis=1)
    hits, previous_hits, matches = [], [], []
    for (match, _), group in scored.groupby(["match_id", "team_id"]):
        xi, _ = select_expected_xi(group, ["p_start", "p_appear"])
        previous, _ = select_expected_xi(group, ["start_last", "start_5"])
        hits.append(float(xi.status.eq(2).sum()) / 11)
        previous_hits.append(float(previous.status.eq(2).sum()) / 11)
        matches.append(match)
    paired = pd.DataFrame({"match": matches, "delta": np.asarray(hits) - previous_hits}).groupby("match").delta.mean().to_numpy()
    rng = np.random.default_rng(42)
    draws = paired[rng.integers(0, len(paired), size=(2000, len(paired)))].mean(axis=1)
    return {"rows": len(frame), "team_matches": len(hits),
            "log_loss": float(log_loss(y, probs, labels=[0, 1, 2])),
            "start_brier": float(np.mean((probs[:, 2] - (y == 2)) ** 2)),
            "appearance_brier": float(np.mean((probs[:, 1:].sum(axis=1) - (y > 0)) ** 2)),
            "xi_recall": float(np.mean(hits)), "previous_xi_recall": float(np.mean(previous_hits)),
            "xi_recall_delta_vs_previous_95ci": np.quantile(draws, [.025, .975]).tolist()}


PARAMS = dict(n_estimators=120, learning_rate=.03, max_depth=3, num_leaves=7,
              min_child_samples=80, reg_lambda=5, random_state=42, n_jobs=2, verbosity=-1)


def player_links(directory):
    links = pd.read_csv(Path(directory) / "fotmob_player_crosswalk.csv").dropna(subset=["understat_id"])
    if links.person_id.duplicated().any():
        raise ValueError("Ambiguous FotMob-Understat player link")
    ids = "UND_" + links.understat_id.astype(str).str.replace(r"^UND_", "", regex=True).str.replace(r"\.0$", "", regex=True)
    return dict(zip(links.person_id.astype(int), ids))


def linked_performance_evaluation(frame, p_appear, directory, models_dir):
    """Evaluate weighted performance on the explicitly linked, sourced cohort.

    Build the same five-appearance features as PlayerProjector, using a backward
    search for each forecast date (same-date observations are excluded).
    """
    projector = PlayerProjector(models_dir=models_dir)
    mapping = player_links(directory)
    sample = frame.copy()
    sample["understat_id"] = sample.person_id.map(mapping)
    sample["p_appear"] = p_appear
    groups = {pid: g.sort_values("date") for pid, g in projector.observations.groupby("player_id")}
    features = []
    indices = []
    targets = []
    for pid, forecast in sample.dropna(subset=["understat_id"]).groupby("understat_id"):
        history = groups.get(pid)
        if history is None:
            continue
        history = history.reset_index(drop=True)
        positions = np.searchsorted(history.date.to_numpy(), forecast.date.to_numpy(), side="left") - 1
        means = history[RAW_COLUMNS + TARGETS].rolling(5, min_periods=1).mean()
        truth = {r.date: r for r in history.itertuples()}
        for (idx, row), pos in zip(forecast.iterrows(), positions):
            if pos < 0 or (pd.Timestamp(row.date) - pd.Timestamp(history.iloc[pos].date)).days > 200:
                continue
            actual = truth.get(row.date)
            # A nonappearance is a real zero; missing measurements on an appearance are not.
            if row.status > 0 and actual is None:
                continue
            values = {f"mean_{key}": float(means.iloc[pos][key]) for key in RAW_COLUMNS + TARGETS}
            values["last_minutes"] = float(history.iloc[pos].minutes_played)
            features.append(values)
            indices.append(idx)
            targets.append((0. if row.status == 0 else actual.impact,
                            0. if row.status == 0 else actual.goal_involvement))
    if not features:
        return {"rows": 0}
    x = pd.DataFrame(features)
    targets = np.asarray(targets)
    appearance = sample.loc[indices, "p_appear"].to_numpy()
    impact = np.maximum(0, _predict(projector.models["impact"], x, "impact"))
    gi = np.clip(_predict(projector.models["goal_involvement"], x, "goal_involvement"), 0, 1)
    return {"rows": len(x), "eligible_pool_rows": len(frame),
            "cohort": "Current accepted FotMob-Understat links with recent sourced history; not full historical squads.",
            "impact_mae_weighted": float(mean_absolute_error(targets[:, 0], impact * appearance)),
            "impact_mae_unweighted": float(mean_absolute_error(targets[:, 0], impact)),
            "gi_brier_weighted": float(np.mean((targets[:, 1] - gi * appearance) ** 2)),
            "gi_brier_unweighted": float(np.mean((targets[:, 1] - gi) ** 2))}


def train(directory=FOTMOB_DIR, models_dir=MODELS_DIR):
    events = load_events(directory)
    rows, _, coverage = build_rows(events)
    splits = {"train": rows[rows.season.between(2020, 2023)],
              "validation": rows[rows.season.eq(2024)], "retrospective": rows[rows.season.eq(2025)]}
    if any(x.empty for x in splits.values()):
        raise ValueError("Missing chronological selection split")
    fit, val = splits["train"], splits["validation"]
    model = LGBMClassifier(**PARAMS).fit(fit[FEATURES], fit.status.astype(int))
    model = model if log_loss(val.status, probabilities(model, val), labels=[0, 1, 2]) < log_loss(val.status, baseline(val), labels=[0, 1, 2]) else None
    report = {"fit_through": fit.date.max(), "features": FEATURES, "note": NOTE,
              "selection": "lightgbm" if model is not None else "rolling_rates", "evaluation": {},
              "split_rows": {key: len(value) for key, value in splits.items()},
              "limitations": ["Historical candidate pools start at first observed squad inclusion; debutants can be missed.",
                              "No historical injury reconstruction or future career-spell membership.",
                              "2025/26 is retrospective; no model selection on that season."]}
    conditional = {}
    for name, target, status in [("start_minutes", "minutes_played", 2), ("sub_minutes", "minutes_played", 1)]:
        eligible = lambda f: f[f.status.eq(status) & f[target].notna()]
        a, b = eligible(fit), eligible(val)
        prior = float(a[target].mean())
        reg = LGBMRegressor(**PARAMS)
        reg.fit(a[FEATURES], a[target])
        pred = reg.predict(b[FEATURES])
        fallback = b[name].fillna(prior).to_numpy()
        score = lambda y, p: float(mean_absolute_error(y, p))
        chosen = reg if score(b[target], pred) < score(b[target], fallback) else None
        conditional[name] = {"model": chosen, "prior": prior}
        report.setdefault("conditional", {})[name] = {"selected": "lightgbm" if chosen is not None else "rolling_mean",
                                                     "validation_candidate_mae": score(b[target], pred),
                                                     "validation_rolling_mae": score(b[target], fallback),
                                                     "validation_rows": len(b), "validation_score": score(b[target], pred if chosen is not None else fallback)}
    bundle = {"selection": model, "conditional": conditional, "report": report}
    for name, frame in splits.items():
        if name == "train":
            continue
        p = probabilities(model, frame)
        out = project(bundle, frame)
        observed = frame.minutes_played.notna()
        cov = coverage[coverage.season.eq(int(frame.season.iloc[0]))]
        report["evaluation"][name] = {"selected": evaluate(frame, p), "rolling_rates": evaluate(frame, baseline(frame)),
                "candidate_starter_coverage": float(cov.known_starters.sum() / cov.starters.sum()),
                "team_matches_including_empty_pools": len(cov),
                "xi_recall_including_empty_pools": evaluate(frame, p)["xi_recall"] * frame.groupby(["match_id", "team_id"]).ngroups / len(cov),
                "unconditional_minutes_mae": float(mean_absolute_error(frame.loc[observed, "minutes_played"], out.loc[observed, "pred_mins"])),
                "rolling_minutes_mae": float(mean_absolute_error(frame.loc[observed, "minutes_played"], frame.loc[observed, "minutes_5"].fillna(0))),
                "minutes_rmse": float(np.sqrt(np.mean((frame.loc[observed, "minutes_played"] - out.loc[observed, "pred_mins"]) ** 2))),
                "rolling_minutes_rmse": float(np.sqrt(np.mean((frame.loc[observed, "minutes_played"] - frame.loc[observed, "minutes_5"].fillna(0)) ** 2)))}
        for key, entry in conditional.items():
            mask = frame.status.eq(2 if key == "start_minutes" else 1) & frame.minutes_played.notna()
            sample = frame.loc[mask]
            predictions = sample[key].fillna(entry["prior"]) if entry["model"] is None else entry["model"].predict(sample[FEATURES])
            report["conditional"][key][name + "_mae"] = float(mean_absolute_error(sample.minutes_played, predictions))
        report["evaluation"][name]["linked_performance"] = linked_performance_evaluation(
            frame, p[:, 1:].sum(axis=1), directory, models_dir)
    report["source_hashes"] = {n: hashlib.sha256((Path(directory) / n).read_bytes()).hexdigest()
                                for n in ["fotmob_matches.csv", "fotmob_lineups.csv", "fotmob_player_match_stats.csv", "fotmob_player_crosswalk.csv"]}
    report["performance_artifact_sha256"] = hashlib.sha256((Path(models_dir) / "player_projection.joblib").read_bytes()).hexdigest()
    path = Path(models_dir)
    path.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, path / ARTIFACT)
    report["artifact_sha256"] = hashlib.sha256((path / ARTIFACT).read_bytes()).hexdigest()
    (path / "player_selection_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return report


def project(bundle, frame):
    out = frame.copy()
    p = probabilities(bundle["selection"], frame)
    out["p_start"], out["p_appear"] = p[:, 2], p[:, 1:].sum(axis=1)
    estimates = {}
    for name, entry in bundle["conditional"].items():
        model = entry["model"]
        estimates[name] = frame[name].fillna(entry["prior"]).to_numpy() if model is None else model.predict(frame[FEATURES])
    out["pred_mins"] = np.clip(p[:, 2] * np.clip(estimates["start_minutes"], 0, 90)
                                + p[:, 1] * np.clip(estimates["sub_minutes"], 0, 90), 0, 90)
    return out


class SelectionProjector:
    def __init__(self, models_dir=MODELS_DIR, directory=FOTMOB_DIR):
        self.bundle = joblib.load(Path(models_dir) / ARTIFACT)
        if self.bundle["report"]["features"] != FEATURES:
            raise ValueError("Unsupported selection features")
        self.events = load_events(directory)
        teams = pd.read_csv(Path(directory) / "fotmob_teams.csv")
        self.teams = dict(zip(teams.team_code, teams.team_id))
        self.understat = player_links(directory)
        self.eligibility = Eligibility(directory)
        try:
            self.performance = PlayerProjector(models_dir=models_dir)
        except (FileNotFoundError, ValueError, KeyError):
            self.performance = None
        self.states = {}

    def predict(self, team_code, as_of, opponent_code=None, known_at=None, hypothetical=False, historical=False):
        cutoff = pd.Timestamp(as_of).strftime("%Y-%m-%d")
        now = pd.Timestamp(known_at) if known_at is not None else pd.Timestamp.now(tz="UTC")
        now = now.tz_localize("UTC") if now.tzinfo is None else now.tz_convert("UTC")
        live = not historical and cutoff >= now.strftime("%Y-%m-%d")
        evidence_time = now if live else min(now, pd.Timestamp(cutoff, tz="UTC"))
        if cutoff not in self.states:
            # Replaying only past events prevents same-day/future lineup leakage.
            state = History()
            past = self.events[self.events.date.lt(cutoff)]
            for _, group in past.groupby(["date", "match_id", "team_id"], sort=True):
                state.update(group)
            self.states = {cutoff: state}
        team = self.teams.get(team_code)
        if team is None:
            return pd.DataFrame()
        frame = self.states[cutoff].pool(int(team), cutoff)
        members, blocked, context = self.eligibility.resolve(
            int(team), cutoff, evidence_time, live, self.teams.get(opponent_code), hypothetical)
        if members is not None:
            if not frame.empty:
                departed = frame[~frame.person_id.isin(members)]
                context["excluded"] += [{"person_id": int(r.person_id), "name": r.name,
                                         "reason": "not in current squad"} for r in departed.itertuples()]
                frame = frame[frame.person_id.isin(members)].copy()
            known = set(frame.person_id) if not frame.empty else set()
            newcomers = []
            for pid, person in members.items():
                if pid not in known:
                    row = dict.fromkeys(FEATURES, 0.)
                    row.update(person_id=pid, player_id=f"FM_{pid}", name=person["name"],
                               history_as_of=None, start_minutes=np.nan, sub_minutes=np.nan,
                               impact_mean=np.nan, gi_mean=np.nan, days_since_start=365,
                               days_since_squad=0, rest_days=7)
                    newcomers.append(row)
            if newcomers:
                frame = pd.concat([frame, pd.DataFrame(newcomers)], ignore_index=True)
                count = len(newcomers)
                subject = "player has" if count == 1 else "players have"
                context["notes"].append(f"{count} current squad {subject} no prior league squad history at this club.")
            if not frame.empty:
                frame["name"] = frame.person_id.map({pid: p["name"] for pid, p in members.items()})
                frame["role_group"] = frame.person_id.map({pid: position_role(p) for pid, p in members.items()})
                frame["position_options"] = frame.person_id.map({pid: p.get("positionIdsDesc", "") for pid, p in members.items()})
                frame["position_options_as_of"] = context["roster_as_of"]
                for feature, role in [("is_gk", "GK"), ("is_mid", "CM"), ("is_forward", "ST")]:
                    frame[feature] = frame.role_group.eq(role).astype(int)
                frame["is_def"] = frame.role_group.isin(["CB", "FB_WB"]).astype(int)
        if not frame.empty:
            frame = frame[~frame.person_id.isin(blocked)].copy()
        if live and context["status"] == "verified" and (frame.empty or not frame.role_group.eq("GK").any()):
            context["status"] = "withheld"
            context["notes"].append("No eligible goalkeeper is recorded in the verified squad; the predicted XI is withheld.")
            frame = frame.iloc[:0]
        if frame.empty:
            frame.attrs["eligibility"] = context
            return frame
        out = project(self.bundle, frame)
        out["pred_perf"], out["pred_gi_pct"] = np.nan, np.nan
        ids = out.person_id.map(self.understat)
        if self.performance is not None:
            conditional = self.performance.predict(set(ids.dropna()), cutoff)
            if not conditional.empty:
                conditional = conditional.set_index("player_id")
                out["pred_perf"] = ids.map(conditional.pred_perf) * out.p_appear
                out["pred_gi_pct"] = ids.map(conditional.pred_gi_pct) * out.p_appear
        out.attrs["eligibility"] = context
        return out


if __name__ == "__main__":
    train()
