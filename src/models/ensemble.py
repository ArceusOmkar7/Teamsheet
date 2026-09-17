"""
src/models/ensemble.py
======================
Production Simplex-Weighted Ensemble & Calibrated Inference Engine.

Integrates the findings from Phase 5 (5A-5D):
  1. Level-0 Models:
     - CatBoost Classifier (SOTA symmetric oblivious trees)
     - XGBoost Classifier (Optuna regularized, shallow depth 2)
     - LightGBM Classifier (Optuna regularized, shallow depth 2)
     - MatchOrdinalNet (7-class discrete margin neural network)
  2. Level-1 Simplex Blend:
     Convex weights learned via LogLoss minimization across walk-forward folds:
     - CatBoost:        77.06%
     - XGBoost:         10.46%
     - MatchOrdinalNet:  8.59%
     - LightGBM:         3.90%
  3. Probability Calibration:
     TemperatureScaler (T = 1.1056) reducing ECE to 0.0292.
  4. Decision-Theoretic Threshold Scaling:
     Post-hoc alpha=1.70 scaling on draw probability to optimize Macro F1 and
     draw recall without corrupting fair probabilities.
  5. Two-Stage Goal Difference Regressor:
     LightGBM Regressor conditioned on stage-1 match probabilities [P_H, P_D, P_A, P_H - P_A].
"""

import json
import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, Any, Optional, Union, List, Tuple
import torch

from src.utils.config import MODELS_DIR
from src.models.neural_net import MatchOrdinalNet
from src.models.calibration import TemperatureScaler

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

DEFAULT_SIMPLEX_WEIGHTS = {
    "CatBoost": 0.7706,
    "XGBoost": 0.1046,
    "MatchOrdinalNet": 0.0859,
    "LightGBM": 0.0390
}
DEFAULT_DRAW_ALPHA = 1.70
DEFAULT_TEMPERATURE = 1.1056

class ProductionEnsemble:
    """
    High-performance production inference ensemble for Premier League match outcomes.
    Combines CatBoost, XGBoost, LightGBM, and MatchOrdinalNet using learned simplex weights,
    post-hoc temperature calibration, and decision-theoretic thresholding.
    """
    def __init__(self, models_dir: Path = MODELS_DIR):
        self.models_dir = Path(models_dir)
        self.metadata = self._load_metadata()
        
        # Level-0 models
        self.catboost_model = joblib.load(self.models_dir / "catboost_production.joblib")
        self.xgboost_model = joblib.load(self.models_dir / "xgboost_production.joblib")
        self.lightgbm_model = joblib.load(self.models_dir / "lightgbm_production.joblib")
        
        # Neural net & scaler
        self.scaler_nn = joblib.load(self.models_dir / "scaler_production_61feat.joblib")
        self.feature_names = self.metadata.get("features", [])
        input_dim = len(self.feature_names) if self.feature_names else 61
        
        self.ordinal_net = MatchOrdinalNet(input_dim=input_dim).to(DEVICE)
        state_dict = torch.load(self.models_dir / "ordinal_net_production.pt", map_location=DEVICE)
        self.ordinal_net.load_state_dict(state_dict)
        self.ordinal_net.eval()
        
        # Calibrator
        self.calibrator = TemperatureScaler().to(DEVICE)
        calibrator_path = self.models_dir / "calibrator_phase5d.pt"
        if calibrator_path.exists():
            self.calibrator.load(calibrator_path)
        else:
            self.calibrator.temperature.data.fill_(DEFAULT_TEMPERATURE)
            
        # Two-stage goal difference regressor
        gd_path = self.models_dir / "two_stage_gd_model.joblib"
        self.gd_regressor = joblib.load(gd_path) if gd_path.exists() else None
        
        # Simplex weights
        meta_weights = self.metadata.get("simplex_weights", {})
        self.weights = [
            meta_weights.get("CatBoost", DEFAULT_SIMPLEX_WEIGHTS["CatBoost"]),
            meta_weights.get("XGBoost", DEFAULT_SIMPLEX_WEIGHTS["XGBoost"]),
            meta_weights.get("LightGBM", DEFAULT_SIMPLEX_WEIGHTS["LightGBM"]),
            meta_weights.get("MatchOrdinalNet", DEFAULT_SIMPLEX_WEIGHTS["MatchOrdinalNet"])
        ]
        total_w = sum(self.weights)
        self.weights = [w / total_w for w in self.weights]
        
        self.draw_alpha = float(self.metadata.get("threshold_alpha_draw", DEFAULT_DRAW_ALPHA))

    def _load_metadata(self) -> Dict[str, Any]:
        meta_file = self.models_dir / "best_ensemble_meta.json"
        if meta_file.exists():
            with open(meta_file, "r") as f:
                return json.load(f)
        return {}

    def _ensure_2d_array(self, X: Union[np.ndarray, pd.DataFrame, pd.Series]) -> np.ndarray:
        if isinstance(X, pd.Series):
            if self.feature_names and all(c in X.index for c in self.feature_names):
                return X[self.feature_names].values.astype(float).reshape(1, -1)
            return X.values.astype(float).reshape(1, -1)
        if isinstance(X, pd.DataFrame):
            if self.feature_names and all(c in X.columns for c in self.feature_names):
                return X[self.feature_names].values.astype(float)
            return X.values.astype(float)
        arr = np.asarray(X, dtype=float)
        if arr.ndim == 1:
            arr = arr.reshape(1, -1)
        return arr

    def predict_base_probabilities(self, X: Union[np.ndarray, pd.DataFrame]) -> List[np.ndarray]:
        """Returns [P_catboost, P_xgboost, P_lightgbm, P_ordinal_net]."""
        X_arr = self._ensure_2d_array(X)
        p_cb = self.catboost_model.predict_proba(X_arr)
        p_xgb = self.xgboost_model.predict_proba(X_arr)
        p_lgb = self.lightgbm_model.predict_proba(X_arr)
        
        X_scaled = self.scaler_nn.transform(X_arr)
        with torch.no_grad():
            x_t = torch.tensor(X_scaled, dtype=torch.float32).to(DEVICE)
            logits, _ = self.ordinal_net(x_t)
            p_ord = torch.softmax(logits, dim=-1).cpu().numpy()
            
        return [p_cb, p_xgb, p_lgb, p_ord]

    def predict_proba(
        self,
        X: Union[np.ndarray, pd.DataFrame],
        calibrate: bool = True
    ) -> np.ndarray:
        """
        Computes simplex-weighted blend probabilities.
        If calibrate=True, applies post-hoc Temperature Scaling.
        Returns ndarray of shape (N, 3) where columns are [P(Home), P(Draw), P(Away)].
        """
        base_probs = self.predict_base_probabilities(X)
        blended = np.zeros_like(base_probs[0])
        for w, p in zip(self.weights, base_probs):
            blended += w * p
            
        if calibrate and self.calibrator is not None:
            eps = 1e-7
            logits = np.log(np.clip(blended, eps, 1.0 - eps))
            return self.calibrator.predict_proba(logits)
            
        return blended

    def predict(
        self,
        X: Union[np.ndarray, pd.DataFrame],
        alpha: Optional[float] = None,
        calibrate: bool = True
    ) -> np.ndarray:
        """
        Predicts discrete match outcome labels:
          0 -> Home Win
          1 -> Draw
          2 -> Away Win
        Applies decision-theoretic draw threshold alpha (default 1.70).
        """
        probs = self.predict_proba(X, calibrate=calibrate)
        scale_val = self.draw_alpha if alpha is None else float(alpha)
        
        scaled = probs.copy()
        scaled[:, 1] *= scale_val
        return np.argmax(scaled, axis=1)

    def predict_goal_diff(self, X: Union[np.ndarray, pd.DataFrame]) -> np.ndarray:
        """
        Predicts continuous goal difference using the two-stage conditioned regressor.
        Returns ndarray of shape (N,).
        """
        X_arr = self._ensure_2d_array(X)
        if self.gd_regressor is None:
            # Fallback: estimate from outcome probabilities
            probs = self.predict_proba(X_arr)
            return (probs[:, 0] - probs[:, 2]) * 1.5
            
        # Stage 1: CatBoost probabilities
        p_st1 = self.catboost_model.predict_proba(X_arr)
        cond_features = np.column_stack([p_st1, p_st1[:, 0] - p_st1[:, 2]])
        X_conditioned = np.hstack([X_arr, cond_features])
        
        return self.gd_regressor.predict(X_conditioned)
