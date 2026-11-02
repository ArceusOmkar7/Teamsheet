"""Report observed active-season coverage without hiding missing source data.

Inputs: processed matches/player logs/features and raw Understat schedule.
Outputs: coverage counts, missing IDs, constant-feature diagnostics; no imputation.
Decision: completeness is a data check, not a claim that custom-fixture inputs or
legacy models are production-ready. Source-feed disagreement remains explicit.
Run: python -m src.data_collection.data_quality
"""

import json
from datetime import datetime, timezone
from pathlib import Path, PureWindowsPath

import pandas as pd

from src.preprocessing.entity_resolver import resolve_team_id
from src.utils.config import PROCESSED_DIR, RAW_STATS_DIR


def coverage_report(processed_dir=PROCESSED_DIR, raw_stats_dir=RAW_STATS_DIR, season=None):
    report = {"checked_at_utc": datetime.now(timezone.utc).isoformat(), "season": season,
              "processed_data_complete": False, "errors": []}
    state_path = processed_dir / "ingestion_status.json"
    try:
        report["last_ingestion"] = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else None
    except (OSError, ValueError) as exc:
        report["last_ingestion"] = None
        report["errors"].append(f"Ingestion status unavailable: {exc}")
    try:
        matches = pd.read_csv(processed_dir / "matches.csv")
        if matches.empty:
            raise ValueError("No processed matches")
        season = season or str(matches.season.max())
        current = matches[matches.season.eq(season)].copy()
        if current.empty:
            raise ValueError(f"No processed matches for {season}")
        if current.match_id.duplicated().any():
            raise ValueError("Duplicate processed match IDs")
        report.update(season=season, processed_matches=len(current), latest_result_date=str(current.date.max()))
        expected = set(current.match_id)
        raw_path = raw_stats_dir / "understat_matches_raw.csv"
        source = pd.read_csv(raw_path) if raw_path.exists() else pd.DataFrame()
        game_map = {f"M_{int(m.game_id)}": f"{int(m.season_id)}_{resolve_team_id(m.home_team)}_VS_{resolve_team_id(m.away_team)}"
                    for m in source.itertuples()} if not source.empty else {}
        xg_missing = current.loc[current[["home_xg", "away_xg"]].isna().any(axis=1), "match_id"].tolist()
        player_path = processed_dir / "player_match_stats.csv"
        if player_path.exists():
            stats = pd.read_csv(player_path, usecols=lambda col: col in ["match_id", "team_id", "player_id", "shots_on_target"])
            report["observed_shots_on_target_rows"] = int(stats.shots_on_target.notna().sum()) if "shots_on_target" in stats else 0
            report["legacy_player_projection_inputs_available"] = report["observed_shots_on_target_rows"] > 0
            stats["match_id"] = stats.match_id.map(game_map).fillna(stats.match_id)
            counts = stats.groupby(["match_id", "team_id"]).player_id.nunique().to_dict()
        else:
            counts = {}
        player_missing = [m.match_id for m in current.itertuples()
                          if counts.get((m.match_id, m.home_team_id), 0) < 11
                          or counts.get((m.match_id, m.away_team_id), 0) < 11]
        feature_path = processed_dir / "match_features.csv"
        missing_features, constant = list(expected), []
        if feature_path.exists():
            features = pd.read_csv(feature_path)
            features = features[features.match_id.isin(expected)]
            missing_features = sorted(expected - set(features.match_id))
            lineup = [c for c in features if "expected_" in c or "starter_availability" in c or "fatigue" in c or "bench_quality" in c]
            constant = [c for c in lineup if len(features) >= 20 and features[c].nunique(dropna=False) <= 1]
        extra = []
        if not source.empty:
            source = source[(source.season_id.astype(str).str.replace(r"\.0$", "", regex=True) == season[:4])
                            & source.is_result.astype(str).str.lower().eq("true")]
            ids = {f"{season[:4]}_{resolve_team_id(m.home_team)}_VS_{resolve_team_id(m.away_team)}" for m in source.itertuples()}
            extra = sorted(ids - expected)
            report["understat_completed_matches"] = len(ids)
        report["coverage_source"] = "raw_understat_cache"
        audit_path = processed_dir / "source_reconciliation.json"
        if audit_path.exists():
            # Trust the immutable source bytes, not cached summary counts.
            pointer = json.loads(audit_path.read_text(encoding="utf-8"))
            audit = source_reconciliation(_relocate_snapshot_pointer(pointer["snapshot"], processed_dir))
            if audit["season"] == season:
                ids = set(audit["result_match_ids"])
                extra = sorted(ids - expected)
                report.update(understat_completed_matches=len(ids),
                              coverage_source="verified_live_snapshot",
                              source_captured_at_utc=audit["captured_at_utc"],
                              latest_source_result_date=audit["latest_result_date"],
                              football_data_results=audit["coverage"].get("football_data_results"))
                missing = [row for row in audit["pending"] if row["match_id"] in extra]
                unconfirmed = [row for row in missing if not row["settlement_confirmed"]]
                report["results_awaiting_final_confirmation"] = len(unconfirmed)
                report["provisionally_finished_results"] = sum(bool(row.get("fpl_finished_provisional")) for row in unconfirmed)
                report["confirmed_results_not_processed"] = len(extra) - len(unconfirmed)
        report.update(missing_xg_matches=len(xg_missing), missing_xg_match_ids=xg_missing,
                      missing_player_matches=len(player_missing), missing_player_match_ids=player_missing,
                      missing_feature_matches=len(missing_features), missing_feature_match_ids=missing_features,
                      understat_results_not_in_processed=len(extra), unmerged_result_match_ids=extra,
                      constant_lineup_features=constant)
        quarantine_path = processed_dir / "player_features_quarantine.csv"
        report["quarantined_player_feature_rows"] = len(pd.read_csv(quarantine_path)) if quarantine_path.exists() else 0
        if extra:
            report["source_gap_reason"] = "Newer source results still need the ingestion checks. Final confirmation and full match coverage are checked separately. Player records without a matching processed result stay out of the model features."
        report["processed_data_complete"] = not (xg_missing or player_missing or missing_features or extra)
        report["status"] = "complete" if report["processed_data_complete"] else "incomplete"
    except (OSError, ValueError, KeyError, TypeError) as exc:
        report["errors"].append(str(exc))
        report["status"] = "unverified"
    return report


def _relocate_snapshot_pointer(pointer, processed_dir):
    """Find a transferred immutable snapshot without trusting its old host path."""
    value = str(pointer)
    snapshot = Path(value)
    windows_snapshot = PureWindowsPath(value)
    if snapshot.exists():
        return snapshot
    if not (snapshot.is_absolute() or windows_snapshot.is_absolute()):
        return snapshot
    name = windows_snapshot.name if windows_snapshot.is_absolute() else snapshot.name
    relocated = Path(processed_dir).parent / "live_evaluation" / "snapshots" / name
    return relocated if relocated.exists() else snapshot


def source_reconciliation(snapshot):
    """Audit a hash-verified snapshot; never turn unconfirmed results into matches."""
    from src.data_collection.live_sources import load_snapshot
    manifest, fixtures, results, coverage = load_snapshot(snapshot)
    raw_fixtures = {int(row["id"]): row for row in json.loads(
        (Path(snapshot) / "fpl_fixtures.json").read_text(encoding="utf-8"))}
    pending = results[results.result_source.eq("Understat")]
    return {"snapshot": str(Path(snapshot).resolve()), "captured_at_utc": manifest["captured_at_utc"],
            "season": f"{manifest['year']}-{manifest['year'] + 1}",
            "result_match_ids": sorted(results.match_id.tolist()),
            "latest_result_date": str(results.date.max().date()),
            "coverage": coverage, "pending": [
                {"match_id": row.match_id, "date": str(row.date.date()),
                 "fpl_finished": bool(fixtures.loc[row.match_id, "fpl_finished"]),
                 "fpl_finished_provisional": raw_fixtures[int(fixtures.loc[row.match_id, "fpl_id"])].get("finished_provisional"),
                 "settlement_confirmed": bool(row.settlement_confirmed)} for row in pending.itertuples()]}


if __name__ == "__main__":
    result = coverage_report()
    (PROCESSED_DIR / "data_quality.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
