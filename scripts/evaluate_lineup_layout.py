"""Frozen selection weights: compare broad-role XI against sourced formation constraints."""
import hashlib
import json
from pathlib import Path

import joblib
import numpy as np

from src.features.expected_xi import select_expected_xi
from src.models.lineup_layout import position_lineup
from src.models.player_selection import ARTIFACT, FOTMOB_DIR, build_rows, load_events, probabilities
from src.utils.config import MODELS_DIR


def main():
    events = load_events()
    rows, _, coverage = build_rows(events, cutoff="2026-06-01")
    bundle = joblib.load(MODELS_DIR / ARTIFACT)
    report = {"note": "Formation-constrained selection of XI only; learned weights, per-player probabilities and conditional projections unchanged.",
              "artifact_sha256": hashlib.sha256((MODELS_DIR / ARTIFACT).read_bytes()).hexdigest(),
              "layout_code_sha256": hashlib.sha256(Path('src/models/lineup_layout.py').read_bytes()).hexdigest(),
              "evaluation": {}}
    for season in (2024, 2025):
        frame = rows[rows.season.eq(season)].copy()
        probs = probabilities(bundle["selection"], frame)
        frame["p_start"], frame["p_appear"] = probs[:, 2], probs[:, 1:].sum(axis=1)
        scores, positioned = [], 0
        for (match, team), group in frame.groupby(["match_id", "team_id"]):
            baseline, _ = select_expected_xi(group, ["p_start", "p_appear"])
            ranked = group.sort_values(["p_start", "p_appear", "player_id"], ascending=[False, False, True])
            xi, context = position_lineup(ranked, events, team, group.date.iloc[0], choose=True)
            if context["status"] != "positioned":
                xi = baseline
            else:
                positioned += 1
            scores.append((int(match), int(baseline.status.eq(2).sum()), int(xi.status.eq(2).sum())))
        samples = np.asarray(scores)
        deltas = []
        for match in np.unique(samples[:, 0]):
            values = samples[samples[:, 0] == match]
            deltas.append(((values[:, 2] - values[:, 1]) / 11).mean())
        delta = np.asarray(deltas)
        rng = np.random.default_rng(42)
        bootstrap = delta[rng.integers(0, len(delta), size=(2000, len(delta)))].mean(axis=1)
        total = int(coverage[coverage.season.eq(season)].shape[0])
        report["evaluation"][str(season)] = {
            "team_matches": len(samples), "team_matches_including_empty_pools": total,
            "positioned": positioned, "fallback": len(samples) - positioned,
            "broad_xi_recall": float(samples[:, 1].mean() / 11),
            "formation_xi_recall": float(samples[:, 2].mean() / 11),
            "broad_recall_including_empty_pools": float(samples[:, 1].sum() / (11 * total)),
            "formation_recall_including_empty_pools": float(samples[:, 2].sum() / (11 * total)),
            "recall_delta_95ci": np.quantile(bootstrap, [.025, .975]).tolist(),
        }
        print(season, report["evaluation"][str(season)], flush=True)
    (MODELS_DIR / "player_layout_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
