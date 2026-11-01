"""
src/models/predict_fixture.py
==============================
End-to-End Inference Engine — FixturePredictor.

Match probabilities, expected goal difference and over/under 2.5 come from the production
score model (src/models/score_model.py: Poisson score matrix on the odds-derived Elo, chosen
in pre-registered experiment b2-09, and a shots-on-target Elo, added after b2-16). Player
projections come from src/models/player_projection.py.
Provides two prediction entry-points:

  predictor.predict_by_match_id(match_id, horizon)
      → Looks up an existing fixture by ID in match_features.csv and runs inference.

  predictor.predict_fixture(home_team, away_team, horizon)
      → Builds a synthetic feature row from each team's most recent rolling context
        and runs inference on an upcoming fixture.

Both return a structured dict:
  fixture        — metadata (teams, date, venue, matchweek)
  tactical_context — Elo ratings, form points, attack-vs-defense edge
  probabilities  — home_win_pct, draw_pct, away_win_pct, fair odds,
                   expected_goal_diff, over/under 2.5 pct
  market_comparison — market odds + betting edge vs model
  players        — selection-weighted player projections and a predicted XI per team

CLI:
  uv run python -m src.models.predict_fixture --home Arsenal --away Chelsea
  uv run python -m src.models.predict_fixture --match-id 2024_SOU_VS_ARS --json
"""

import argparse
import json
import joblib
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple
import numpy as np
import pandas as pd
import torch
from src.features.expected_xi import select_expected_xi
from src.models.lineup_layout import position_lineup

from src.utils.config import PROCESSED_DIR, MODELS_DIR
from src.preprocessing.entity_resolver import resolve_team_id, FULL_TEAM_NAMES
from src.models.neural_net import MatchMLP, PlayerMLP
from src.models.calibration import TemperatureScaler
from src.models.score_model import COVARIATES, OddsEloBook, ScoreModel
from src.models.player_selection import SelectionProjector, NOTE as PLAYER_PROJECTION_NOTE
from src.models.splits import (
    PRE_LINEUP_MATCH_FEATURES,
    CONFIRMED_LINEUP_MATCH_FEATURES,
)

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

class FixturePredictor:
    """
    End-to-end inference engine that loads the production score model (odds-Elo
    Poisson score matrix) and the player projector, evaluates match outcome
    probabilities, expected goal difference and player performance metrics, and
    formats combined prediction cards.
    """
    def __init__(self, models_dir: Path = MODELS_DIR):
        self.models_dir = Path(models_dir)
        self.metadata = self._load_metadata()
        self.scaler_m_pre = joblib.load(self.models_dir / "scaler_match_pre.joblib")
        self.scaler_m_conf = joblib.load(self.models_dir / "scaler_match_conf.joblib")
        self.scaler_p = joblib.load(self.models_dir / "scaler_player.joblib")
        
        self.calibrator_pre = TemperatureScaler().to(DEVICE)
        self.calibrator_pre.load(self.models_dir / "calibrator_match_pre.pt")
        
        self.calibrator_conf = TemperatureScaler().to(DEVICE)
        self.calibrator_conf.load(self.models_dir / "calibrator_match_conf.pt")
        
        self.model_m_pre = self._load_match_model(mode="pre_lineup")
        self.model_m_conf = self._load_match_model(mode="confirmed_lineup")
        self.model_player = self._load_player_model()
        
        # Production match model: odds-Elo + shots-on-target-Elo Poisson score matrix (b2-09, b2-16)
        try:
            self.score_model = ScoreModel.load(self.models_dir / "score_model.json")
            self.odds_elo = OddsEloBook()
        except (FileNotFoundError, ValueError, KeyError) as e:
            print(f"Notice: Running without the production score model: {e}")
            self.score_model, self.odds_elo = None, None
        
        # Load reference datasets
        self.mf_df = pd.read_csv(PROCESSED_DIR / "match_features.csv")
        self.known_match_ids = set(self.mf_df.match_id)
        self.pf_df = pd.read_csv(PROCESSED_DIR / "player_features.csv")
        self.player_projection_warning = None
        self.player_projector = None
        try:
            self.player_projector = SelectionProjector(models_dir=self.models_dir)
        except (FileNotFoundError, ValueError, KeyError) as exc:
            self.player_projection_warning = "Player projections are unavailable; the sourced player model must be built and validated."
            print(f"[Player projections] {exc}")

    def _load_metadata(self) -> Dict[str, Any]:
        meta_path = self.models_dir / "model_metadata.json"
        if not meta_path.exists():
            raise FileNotFoundError(f"Model metadata not found at {meta_path}. Run training first.")
        with open(meta_path, "r") as f:
            return json.load(f)

    def _load_match_model(self, mode: str = "pre_lineup") -> MatchMLP:
        cfg_key = "best_match_pre_cfg" if mode == "pre_lineup" else "best_match_conf_cfg"
        cfg = self.metadata[cfg_key]
        features = self.metadata["pre_lineup_features"] if mode == "pre_lineup" else self.metadata["conf_lineup_features"]
        
        model = MatchMLP(
            input_dim=len(features),
            hidden_dims=cfg["hidden_dims"],
            activation=cfg["activation"],
            norm_type=cfg["norm_type"],
            dropout=cfg["dropout"]
        ).to(DEVICE)
        
        weights_file = "match_mlp_pre_lineup.pt" if mode == "pre_lineup" else "match_mlp_conf_lineup.pt"
        state = torch.load(self.models_dir / weights_file, map_location=DEVICE)
        model.load_state_dict(state)
        model.eval()
        return model

    def _load_player_model(self) -> PlayerMLP:
        cfg = self.metadata["best_player_cfg"]
        input_dim = len(self.metadata["player_features"])
        
        model = PlayerMLP(
            input_dim=input_dim,
            hidden_dims=cfg["hidden_dims"],
            activation=cfg["activation"],
            norm_type=cfg["norm_type"],
            dropout=cfg["dropout"]
        ).to(DEVICE)
        
        state = torch.load(self.models_dir / "player_mlp.pt", map_location=DEVICE)
        model.load_state_dict(state)
        model.eval()
        return model

    def predict_by_match_id(self, match_id: str, horizon: str = "pre_lineup") -> Dict[str, Any]:
        """Predicts outcome and player stats for an existing match in the dataset."""
        match_rows = self.mf_df[self.mf_df["match_id"] == match_id]
        if match_rows.empty:
            raise ValueError(f"Match ID '{match_id}' not found in match_features.csv")
        match_row = match_rows.iloc[0].copy()
        if self.odds_elo is not None and match_id in self.odds_elo.played.index:
            for name, value in self.odds_elo.played_covariates.loc[match_id].items():
                match_row[name] = float(value)
        
        return self._predict_from_row(match_row, horizon=horizon)

    def predict_fixture(
        self,
        home_team: str,
        away_team: str,
        horizon: str = "pre_lineup"
    ) -> Dict[str, Any]:
        """
        Predicts an upcoming fixture between two teams using their latest
        available rolling context, Elo ratings, and squad features.
        """
        h_code = resolve_team_id(home_team)
        a_code = resolve_team_id(away_team)
        
        if h_code == "UNKNOWN" or a_code == "UNKNOWN":
            raise ValueError(f"Could not resolve team codes: home='{home_team}' ({h_code}), away='{away_team}' ({a_code})")
        
        # Find latest matches for each team to extract latest rolling context
        home_matches = self.mf_df[(self.mf_df["home_team_id"] == h_code) | (self.mf_df["away_team_id"] == h_code)]
        away_matches = self.mf_df[(self.mf_df["home_team_id"] == a_code) | (self.mf_df["away_team_id"] == a_code)]
        
        if home_matches.empty or away_matches.empty:
            raise ValueError(f"Insufficient historical data for {h_code} or {a_code}")
            
        latest_h_match = home_matches.sort_values(by="date").iloc[-1]
        latest_a_match = away_matches.sort_values(by="date").iloc[-1]
        
        # Build synthetic pre-match feature row
        feat_dict = {}
        
        # 1. Elo ratings
        h_elo = latest_h_match["home_team_elo"] if latest_h_match["home_team_id"] == h_code else latest_h_match["away_team_elo"]
        a_elo = latest_a_match["home_team_elo"] if latest_a_match["home_team_id"] == a_code else latest_a_match["away_team_elo"]
        feat_dict["home_team_elo"] = h_elo
        feat_dict["away_team_elo"] = a_elo
        feat_dict["elo_diff"] = round(h_elo - a_elo, 2)
        
        def safe_num(val, default=0.0):
            return default if (val is None or pd.isna(val)) else float(val)

        # Copy rolling features from respective latest team records
        for prefix, match, t_code in [("home", latest_h_match, h_code), ("away", latest_a_match, a_code)]:
            src_prefix = "home" if match["home_team_id"] == t_code else "away"
            for stat in [
                "points_last_5", "goals_scored_last_5", "goals_conceded_last_5",
                "xg_for_last_5", "xg_against_last_5", "shots_for_last_5",
                "clean_sheets_last_5", "venue_points_last_5", "venue_xg_diff_last_5",
                "rest_days", "matches_last_7_days", "matches_last_14_days"
            ]:
                feat_dict[f"{prefix}_{stat}"] = safe_num(match.get(f"{src_prefix}_{stat}"), 0.0)
                
            for agg, def_val in [
                ("expected_attack_score", 1.50), ("expected_defense_score", 2.00),
                ("expected_creativity_score", 1.00), ("expected_set_piece_score", 0.50),
                ("starter_availability_pct", 0.95), ("squad_rotation_score", 0.15),
                ("confirmed_attack_score", 1.50), ("confirmed_defense_score", 2.00),
                ("confirmed_creativity_score", 1.00), ("confirmed_set_piece_score", 0.50)
            ]:
                feat_dict[f"{prefix}_{agg}"] = safe_num(match.get(f"{src_prefix}_{agg}"), def_val)
                
        # Differentials
        feat_dict["points_diff_last_5"] = round(feat_dict["home_points_last_5"] - feat_dict["away_points_last_5"], 2)
        feat_dict["xg_diff_form_last_5"] = round(
            (feat_dict["home_xg_for_last_5"] - feat_dict["home_xg_against_last_5"]) -
            (feat_dict["away_xg_for_last_5"] - feat_dict["away_xg_against_last_5"]), 3
        )
        feat_dict["rest_days_diff"] = feat_dict["home_rest_days"] - feat_dict["away_rest_days"]
        feat_dict["weather_temp_c"] = 15.0
        feat_dict["weather_rain"] = 0.0
        feat_dict["weather_wind_kmh"] = 15.0
        feat_dict["matchweek"] = 28
        
        # Tactical edge combinations
        h_att = feat_dict.get("home_expected_attack_score", 1.50)
        a_def = feat_dict.get("away_expected_defense_score", 2.00)
        a_att = feat_dict.get("away_expected_attack_score", 1.50)
        h_def = feat_dict.get("home_expected_defense_score", 2.00)
        
        feat_dict["expected_attack_vs_defense_home_edge"] = round(h_att - a_def, 3)
        feat_dict["expected_attack_vs_defense_away_edge"] = round(a_att - h_def, 3)
        feat_dict["expected_attack_vs_defense_ratio_home"] = round(h_att / max(0.01, a_def), 3)
        feat_dict["expected_attack_vs_defense_ratio_away"] = round(a_att / max(0.01, h_def), 3)
        feat_dict["expected_creativity_clash_diff"] = round(
            feat_dict.get("home_expected_creativity_score", 1.0) - feat_dict.get("away_expected_creativity_score", 1.0), 3
        )
        feat_dict["starter_availability_diff"] = round(
            feat_dict.get("home_starter_availability_pct", 0.95) - feat_dict.get("away_starter_availability_pct", 0.95), 3
        )
        
        # Confirmed variants
        h_c_att = feat_dict.get("home_confirmed_attack_score", h_att)
        a_c_def = feat_dict.get("away_confirmed_defense_score", a_def)
        a_c_att = feat_dict.get("away_confirmed_attack_score", a_att)
        h_c_def = feat_dict.get("home_confirmed_defense_score", h_def)
        
        feat_dict["confirmed_attack_vs_defense_home_edge"] = round(h_c_att - a_c_def, 3)
        feat_dict["confirmed_attack_vs_defense_away_edge"] = round(a_c_att - h_c_def, 3)
        feat_dict["confirmed_attack_vs_defense_ratio_home"] = round(h_c_att / max(0.01, a_c_def), 3)
        feat_dict["confirmed_attack_vs_defense_ratio_away"] = round(a_c_att / max(0.01, h_c_def), 3)
        feat_dict["confirmed_creativity_clash_diff"] = round(
            feat_dict.get("home_confirmed_creativity_score", 1.0) - feat_dict.get("away_confirmed_creativity_score", 1.0), 3
        )
        
        # Phase 5 Tactical & Squad Depth Differentials
        feat_dict["corners_diff_last_5"] = safe_num(latest_h_match.get("corners_diff_last_5"), 0.0)
        feat_dict["set_piece_corner_edge_home"] = safe_num(latest_h_match.get("set_piece_corner_edge_home"), 0.0)
        feat_dict["fouls_diff_last_5"] = safe_num(latest_h_match.get("fouls_diff_last_5"), 0.0)
        feat_dict["sot_ratio_diff_last_5"] = safe_num(latest_h_match.get("sot_ratio_diff_last_5"), 0.0)
        feat_dict["starter_fatigue_diff_14d"] = safe_num(latest_h_match.get("starter_fatigue_diff_14d"), 0.0)
        feat_dict["bench_quality_diff"] = safe_num(latest_h_match.get("bench_quality_diff"), 0.0)
        feat_dict["star_absence_diff"] = safe_num(latest_h_match.get("star_absence_diff"), 0.0)
        feat_dict["elo_x_rest_diff"] = round((feat_dict["elo_diff"] / 100.0) * (feat_dict["rest_days_diff"] / 7.0), 3)
        feat_dict["attack_dominance_ratio"] = round(
            (feat_dict["home_xg_for_last_5"] + 0.1) / (feat_dict["away_xg_against_last_5"] + 0.1), 3
        )

        # Phase 6 Dynamic Spatial-Tactical Features (computed from rolling form, zero static priors)
        h_sh = feat_dict.get("home_shots_for_last_5", 14.0)
        h_g = feat_dict.get("home_goals_scored_last_5", 1.5)
        h_xg = feat_dict.get("home_xg_for_last_5", 1.5)
        a_sh = feat_dict.get("away_shots_for_last_5", 12.0)
        a_g = feat_dict.get("away_goals_scored_last_5", 1.2)
        a_xg = feat_dict.get("away_xg_for_last_5", 1.2)
        
        h_pace = np.log1p((h_sh + 1.0) / (h_g + 1.0)) * 10.0
        a_pace = np.log1p((a_sh + 1.0) / (a_g + 1.0)) * 10.0
        feat_dict["tactical_transition_pace_diff"] = round(float(np.clip(h_pace - a_pace, -15.0, 15.0)), 4)
        
        h_opp_xg_s = feat_dict.get("home_xg_against_last_5", 1.2) / (feat_dict.get("home_shots_against_last_5", 12.0) + 0.5)
        a_opp_xg_s = feat_dict.get("away_xg_against_last_5", 1.5) / (feat_dict.get("away_shots_against_last_5", 14.0) + 0.5)
        feat_dict["defensive_compactness_home"] = round(float(700.0 + 200.0 * np.clip(h_opp_xg_s / 0.15, 0.0, 1.0)), 2)
        feat_dict["defensive_compactness_away"] = round(float(700.0 + 200.0 * np.clip(a_opp_xg_s / 0.15, 0.0, 1.0)), 2)
        
        h_load = 2.50 + 0.05 * np.clip(feat_dict.get("home_rest_days", 7.0) - 6.0, -3.0, 3.0) - 0.12 * feat_dict.get("home_matches_last_7_days", 1.0) - 0.04 * feat_dict.get("home_matches_last_14_days", 2.0)
        a_load = 2.50 + 0.05 * np.clip(feat_dict.get("away_rest_days", 7.0) - 6.0, -3.0, 3.0) - 0.12 * feat_dict.get("away_matches_last_7_days", 1.0) - 0.04 * feat_dict.get("away_matches_last_14_days", 2.0)
        feat_dict["high_speed_running_diff"] = round(float(np.clip(h_load - a_load, -1.0, 1.0)), 4)
        
        h_stamina = (feat_dict.get("home_clean_sheets_last_5", 1.0) + 1.0) / (feat_dict.get("home_goals_conceded_last_5", 1.2) + 1.0)
        a_stamina = (feat_dict.get("away_clean_sheets_last_5", 1.0) + 1.0) / (feat_dict.get("away_goals_conceded_last_5", 1.5) + 1.0)
        feat_dict["late_game_intensity_ratio"] = round(float(np.clip(h_stamina / a_stamina, 0.2, 5.0)), 4)
        
        h_sq = h_xg / (h_sh + 0.5)
        a_bd = feat_dict.get("away_shots_against_last_5", 12.0) / (feat_dict.get("away_xg_against_last_5", 1.2) + 0.5)
        feat_dict["shot_box_congestion_edge"] = round(float(np.clip((h_sq * 10.0) - (a_bd * 0.15), -5.0, 5.0)), 4)
        
        # Metadata
        feat_dict["match_id"] = f"PRED_{h_code}_VS_{a_code}"
        feat_dict["home_team_id"] = h_code
        feat_dict["away_team_id"] = a_code
        feat_dict["date"] = pd.Timestamp.now().strftime("%Y-%m-%d")
        feat_dict["season"] = "2026-2027"
        feat_dict["venue"] = FULL_TEAM_NAMES.get(h_code, h_code)
        if self.odds_elo is not None:
            covariates = self.odds_elo.fixture_diffs([(h_code, a_code)])[0]
            feat_dict.update({name: float(v) for name, v in zip(COVARIATES, covariates)})
        
        # Check if either team is relegated / historical
        current_season = "2026-2027"
        h_season = str(latest_h_match.get("season", current_season))
        a_season = str(latest_a_match.get("season", current_season))
        notes = []
        if h_season != current_season:
            notes.append(f"{FULL_TEAM_NAMES.get(h_code, h_code)} is not in the active 2026/27 Premier League (last played: {h_season}).")
        if a_season != current_season:
            notes.append(f"{FULL_TEAM_NAMES.get(a_code, a_code)} is not in the active 2026/27 Premier League (last played: {a_season}).")
        if notes:
            notes.append("Prediction benchmarks against historical Premier League performance.")
            feat_dict["relegation_warning"] = " ".join(notes)
        
        mock_row = pd.Series(feat_dict).fillna(0.0)
        if "relegation_warning" in feat_dict:
            mock_row["relegation_warning"] = feat_dict["relegation_warning"]
        return self._predict_from_row(mock_row, horizon=horizon)

    def _predict_from_row(self, match_row: pd.Series, horizon: str = "pre_lineup") -> Dict[str, Any]:
        match_row = match_row.fillna(0.0).copy()
        mode = "pre_lineup" if horizon == "pre_lineup" else "confirmed_lineup"
        model = self.model_m_pre if mode == "pre_lineup" else self.model_m_conf
        scaler = self.scaler_m_pre if mode == "pre_lineup" else self.scaler_m_conf
        calibrator = self.calibrator_pre if mode == "pre_lineup" else self.calibrator_conf
        features = self.metadata["pre_lineup_features"] if mode == "pre_lineup" else self.metadata["conf_lineup_features"]
        
        # 1. Match Outcome Prediction: production score model, else the legacy calibrated MatchMLP
        use_score_model = self.score_model is not None and all(c in match_row for c in self.score_model.params["covariates"])
        p_over_2_5 = None
        if use_score_model:
            out = self.score_model.predict([[float(match_row[c]) for c in self.score_model.params["covariates"]]])
            probs = out["probs"][0]
            expected_gd = float(out["expected_goal_diff"][0])
            p_over_2_5 = float(out["p_over_2_5"][0])
        else:
            x_raw = match_row[features].values.astype(float).reshape(1, -1)
            x_scaled = scaler.transform(x_raw)
            with torch.no_grad():
                x_t = torch.tensor(x_scaled, dtype=torch.float32).to(DEVICE)
                logits, pred_gd = model(x_t)
                probs = calibrator.predict_proba(logits)[0]
                expected_gd = float(pred_gd.item())
            
        p_home, p_draw, p_away = float(probs[0]), float(probs[1]), float(probs[2])
        
        # Fair decimal odds
        fair_h = round(1.0 / max(1e-4, p_home), 2)
        fair_d = round(1.0 / max(1e-4, p_draw), 2)
        fair_a = round(1.0 / max(1e-4, p_away), 2)
        
        # Market odds comparison (if present in row)
        market_odds = {}
        betting_edges = {}
        if "home_odds" in match_row and pd.notnull(match_row["home_odds"]):
            m_h = float(match_row["home_odds"])
            m_d = float(match_row["draw_odds"])
            m_a = float(match_row["away_odds"])
            market_odds = {"home": m_h, "draw": m_d, "away": m_a}
            betting_edges = {
                "home_edge_pct": round((p_home * m_h - 1.0) * 100, 1),
                "draw_edge_pct": round((p_draw * m_d - 1.0) * 100, 1),
                "away_edge_pct": round((p_away * m_a - 1.0) * 100, 1),
            }
            
        # Over / Under 2.5: from the score model's grid; legacy xG-form Poisson only without it
        if p_over_2_5 is None:
            h_xg = max(0.5, float(match_row.get("home_xg_for_last_5", 1.5)))
            a_xg = max(0.4, float(match_row.get("away_xg_for_last_5", 1.1)))
            total_lambda = min(4.5, h_xg + a_xg)
            # Poisson prob of 0, 1, or 2 goals: exp(-lambda) * (1 + lambda + lambda^2 / 2)
            p_under_2_5 = np.exp(-total_lambda) * (1.0 + total_lambda + 0.5 * (total_lambda ** 2))
            p_under_2_5 = float(np.clip(p_under_2_5, 0.15, 0.85))
            p_over_2_5 = float(1.0 - p_under_2_5)
        
        # 2. Key Player Projections
        h_code = match_row["home_team_id"]
        a_code = match_row["away_team_id"]
        
        eligibility = {"home": {}, "away": {}}
        player_projections = {
            "home_players": self._predict_team_players(h_code, match_row.get("match_id", ""), match_row.get("date"), a_code, eligibility["home"]),
            "away_players": self._predict_team_players(a_code, match_row.get("match_id", ""), match_row.get("date"), h_code, eligibility["away"])
        }
        withheld = [FULL_TEAM_NAMES.get(code, code) for side, code in [("home", h_code), ("away", a_code)]
                    if eligibility[side].get("status") == "withheld"]
        player_warning = self.player_projection_warning
        if withheld:
            player_warning = "Player projections withheld for " + ", ".join(withheld) + ": an eligible squad could not be verified. See squad and availability checks."
        
        return {
            "fixture": {
                "match_id": match_row.get("match_id", "N/A"),
                "home_team_code": h_code,
                "away_team_code": a_code,
                "home_team_name": FULL_TEAM_NAMES.get(h_code, h_code),
                "away_team_name": FULL_TEAM_NAMES.get(a_code, a_code),
                "date": match_row.get("date", "Upcoming"),
                "matchweek": int(match_row.get("matchweek", 1)),
                "venue": match_row.get("venue", FULL_TEAM_NAMES.get(h_code, h_code)),
                "horizon": mode,
            },
            "tactical_context": {
                "home_elo": float(match_row.get("home_team_elo", 1500)),
                "away_elo": float(match_row.get("away_team_elo", 1500)),
                "elo_diff": float(match_row.get("elo_diff", 0.0)),
                "odds_elo_diff": float(match_row["odds_elo_diff"]) if use_score_model else None,
                "sot_elo_diff": float(match_row["sot_elo_diff"]) if use_score_model and "sot_elo_diff" in match_row else None,
                "home_form_points": float(match_row.get("home_points_last_5", 0.0)),
                "away_form_points": float(match_row.get("away_points_last_5", 0.0)),
                "attack_vs_defense_home_edge": float(match_row.get("expected_attack_vs_defense_home_edge", 0.0)),
                "attack_vs_defense_away_edge": float(match_row.get("expected_attack_vs_defense_away_edge", 0.0)),
            },
            "probabilities": {
                "home_win_pct": round(p_home * 100, 1),
                "draw_pct": round(p_draw * 100, 1),
                "away_win_pct": round(p_away * 100, 1),
                "fair_odds": {"home": fair_h, "draw": fair_d, "away": fair_a},
                "expected_goal_diff": round(expected_gd, 2),
                "over_2_5_pct": round(p_over_2_5 * 100, 1),
                "under_2_5_pct": round((1.0 - p_over_2_5) * 100, 1),
                "match_model": "odds_elo_score_matrix" if use_score_model else "legacy_match_mlp",
            },
            "market_comparison": {
                "market_odds": market_odds,
                "edges": betting_edges
            },
            "players": player_projections,
            "player_projection_warning": player_warning,
            "player_projection_note": PLAYER_PROJECTION_NOTE + " Contribution and goal involvement are withheld without recent linked Understat history.",
            "player_eligibility": eligibility,
            "relegation_warning": match_row.get("relegation_warning", None)
        }

    def _predict_team_players(self, team_code: str, match_id: str, as_of=None, opponent_code=None, eligibility_context=None) -> List[Dict[str, Any]]:
        """Select compatible formation slots by starting probability; include nonappearance."""
        if getattr(self, "player_projection_warning", None) or self.player_projector is None:
            return []
        cutoff = pd.Timestamp(as_of or pd.Timestamp.today()).strftime("%Y-%m-%d")
        frame = self.player_projector.predict(team_code, cutoff, opponent_code=opponent_code,
                                              hypothetical=str(match_id).startswith("PRED_"),
                                              historical=match_id in self.known_match_ids)
        if eligibility_context is not None:
            eligibility_context.update(frame.attrs.get("eligibility", {}))
        if frame.empty:
            return []
        ranked = frame.sort_values(["p_start", "p_appear", "player_id"], ascending=[False, False, True], kind="mergesort")
        top, layout = position_lineup(ranked, self.player_projector.events, self.player_projector.teams.get(team_code), cutoff, choose=True)
        if layout["status"] != "positioned":
            top, _ = select_expected_xi(frame, sort_by=["p_start", "p_appear"])
            top, layout = position_lineup(top, self.player_projector.events, self.player_projector.teams.get(team_code), cutoff)
        if eligibility_context is not None:
            eligibility_context["layout"] = layout
        return [{"player_id": r.player_id,
                 "name": r.name,
                 "role": r.role_group, "expected_minutes": int(round(r.pred_mins)),
                 "position": r.position, "position_as_of": r.position_as_of,
                 "lineup_position": r.lineup_position,
                 "pitch_x": float(r.pitch_x) if pd.notna(r.pitch_x) else None,
                 "pitch_y": float(r.pitch_y) if pd.notna(r.pitch_y) else None,
                 "starting_probability_pct": round(float(r.p_start) * 100, 1),
                 "appearance_probability_pct": round(float(r.p_appear) * 100, 1),
                 "projected_fantasy_score": round(float(r.pred_perf), 1) if pd.notna(r.pred_perf) else None,
                 "projected_impact_score": round(float(r.pred_perf), 1) if pd.notna(r.pred_perf) else None,
                 "goal_involvement_pct": round(float(r.pred_gi_pct), 1) if pd.notna(r.pred_gi_pct) else None,
                 "history_as_of": str(r.history_as_of) if pd.notna(r.history_as_of) else None}
                for r in top.itertuples()]

    def format_card(self, pred: Dict[str, Any]) -> str:
        """Renders an ASCII / Unicode Match Prediction Card."""
        f = pred["fixture"]
        t = pred["tactical_context"]
        p = pred["probabilities"]
        m = pred["market_comparison"]
        
        # Check value edges
        edges = m.get("edges", {})
        edge_tags = []
        if edges.get("home_edge_pct", 0) > 3.0:
            edge_tags.append(f"Home +{edges['home_edge_pct']}% Value")
        if edges.get("draw_edge_pct", 0) > 3.0:
            edge_tags.append(f"Draw +{edges['draw_edge_pct']}% Value")
        if edges.get("away_edge_pct", 0) > 3.0:
            edge_tags.append(f"Away +{edges['away_edge_pct']}% Value")
        edge_str = " | ".join(edge_tags) if edge_tags else "No prominent market discrepancy"
        
        lines = [
            "=" * 78,
            f"                  PREMIER LEAGUE MATCH PREDICTION CARD",
            "=" * 78,
            f" FIXTURE:  {f['home_team_name']} ({f['home_team_code']}) vs {f['away_team_name']} ({f['away_team_code']})",
            f" HORIZON:  {f['horizon'].replace('_', ' ').title()} (T-24h Expected XI)",
            f" VENUE:    {f['venue']} | Date: {f['date']} | GW: {f['matchweek']}",
            "-" * 78,
            " TACTICAL RATINGS & DYNAMIC ELO GAP",
            f"   Home Elo: {t['home_elo']:.0f}  |  Away Elo: {t['away_elo']:.0f}  |  Elo Diff: {t['elo_diff']:+.0f}",
            f"   Form (Last 5): {f['home_team_code']} {t['home_form_points']} pts vs {f['away_team_code']} {t['away_form_points']} pts",
            f"   Tactical Edge: Home Att vs Away Def: {t['attack_vs_defense_home_edge']:+.2f}",
            "-" * 78,
            " CALIBRATED MATCH OUTCOME (1X2) PROBABILITIES & ODDS",
            f"   [HOME WIN ({f['home_team_code']})]  {p['home_win_pct']:5.1f}%   (Fair Odds: {p['fair_odds']['home']:.2f})",
            f"   [DRAW]            {p['draw_pct']:5.1f}%   (Fair Odds: {p['fair_odds']['draw']:.2f})",
            f"   [AWAY WIN ({f['away_team_code']})]  {p['away_win_pct']:5.1f}%   (Fair Odds: {p['fair_odds']['away']:.2f})",
            "",
            f"   Expected Goal Margin: {p['expected_goal_diff']:+.2f} goals ({f['home_team_code']})",
            f"   Over 2.5 Goals:       {p['over_2_5_pct']:.1f}%  |  Under 2.5 Goals: {p['under_2_5_pct']:.1f}%",
            f"   Betting Edge:         {edge_str}",
            "-" * 78,
            f" PREDICTED XI (FotMob selection, appearance-weighted impact)",
            f"   {f['home_team_name']} ({f['home_team_code']}):",
        ]
        
        if pred.get("player_projection_warning"):
            lines.append(f"   {pred['player_projection_warning']}")
        for idx, pl in enumerate(pred["players"]["home_players"][:3], 1):
            score = f"{pl['projected_fantasy_score']:.1f}" if pl['projected_fantasy_score'] is not None else "N/A"
            gi = f"{pl['goal_involvement_pct']:.1f}%" if pl['goal_involvement_pct'] is not None else "N/A"
            lines.append(f"     {idx}. {pl['name']:<22} | Role: {pl['role']:<7} | Mins: {pl['expected_minutes']:2d} | Score: {score} | GI: {gi}")
            
        lines.append(f"   {f['away_team_name']} ({f['away_team_code']}):")
        for idx, pl in enumerate(pred["players"]["away_players"][:3], 1):
            score = f"{pl['projected_fantasy_score']:.1f}" if pl['projected_fantasy_score'] is not None else "N/A"
            gi = f"{pl['goal_involvement_pct']:.1f}%" if pl['goal_involvement_pct'] is not None else "N/A"
            lines.append(f"     {idx}. {pl['name']:<22} | Role: {pl['role']:<7} | Mins: {pl['expected_minutes']:2d} | Score: {score} | GI: {gi}")
            
        lines.append("=" * 78)
        return "\n".join(lines)

def main():
    parser = argparse.ArgumentParser(description="Predict Premier League Fixture with Calibrated Neural Networks")
    parser.add_argument("--match-id", type=str, help="Existing match ID from dataset (e.g. 2024_SOU_VS_ARS)")
    parser.add_argument("--home", type=str, help="Home team name or 3-letter code (e.g. Arsenal or ARS)")
    parser.add_argument("--away", type=str, help="Away team name or 3-letter code (e.g. Chelsea or CHE)")
    parser.add_argument("--horizon", type=str, default="pre_lineup", choices=["pre_lineup", "confirmed_lineup"], help="Prediction horizon")
    parser.add_argument("--json", action="store_true", help="Output raw JSON instead of formatted card")
    parser.add_argument("--save-card", type=str, help="Optional filepath to save formatted card or JSON")
    args = parser.parse_args()

    predictor = FixturePredictor()

    if args.match_id:
        result = predictor.predict_by_match_id(args.match_id, horizon=args.horizon)
    elif args.home and args.away:
        result = predictor.predict_fixture(args.home, args.away, horizon=args.horizon)
    else:
        # Default sample fixture: Arsenal vs Chelsea
        print("No fixture specified; demonstrating prediction on sample fixture: Arsenal vs Chelsea...\n")
        result = predictor.predict_fixture("Arsenal", "Chelsea", horizon=args.horizon)

    if args.json:
        output_str = json.dumps(result, indent=2)
    else:
        output_str = predictor.format_card(result)

    print(output_str)

    if args.save_card:
        Path(args.save_card).write_text(output_str, encoding="utf-8")
        print(f"\nPrediction card saved to: {args.save_card}")

if __name__ == "__main__":
    main()
