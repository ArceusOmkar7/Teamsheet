"""
src/models/calibration.py
==========================
Probability Calibration Utilities for Neural Network Output.

Overconfident models assign probabilities like [0.90, 0.07, 0.03] when
the true empirical accuracy at 90% confidence is only 55%. This module
provides two post-hoc calibration methods:

  compute_ece(y_true, y_probs, n_bins)
      → Expected Calibration Error: measures reliability of predicted confidences.
        ECE = 0.0 is perfect calibration; typical uncalibrated NNs have ECE > 0.05.

  TemperatureScaler (PyTorch nn.Module)
      → Parametric calibration: divides logits by a single learned scalar T > 0.
        T > 1 softens (deflates) overconfident predictions.
        T < 1 sharpens under-confident predictions.
        Fitted with L-BFGS on NLL of validation logits. Does NOT change accuracy.

  IsotonicProbabilityCalibrator
      → Non-parametric calibration: fits an independent monotonic regression per
        class on validation probabilities, then renormalizes to the probability simplex.
        Works on any model output (LightGBM, XGBoost, Neural Nets).
"""

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
from sklearn.isotonic import IsotonicRegression
from typing import Tuple, Dict, Optional, Union
from pathlib import Path

# ==============================================================================
# 1. EXPECTED CALIBRATION ERROR (ECE) METRIC
# ==============================================================================

def compute_ece(
    y_true: np.ndarray,
    y_probs: np.ndarray,
    n_bins: int = 10
) -> Tuple[float, np.ndarray, np.ndarray, np.ndarray]:
    """
    Computes Expected Calibration Error (ECE) for multi-class or binary probabilities.
    
    ECE measures the difference between predicted confidence and empirical accuracy:
        ECE = sum_b (|B_b| / N) * |acc(B_b) - conf(B_b)|

    Parameters:
        y_true: Ground truth class indices of shape (N,)
        y_probs: Predicted probability distributions of shape (N, C)
        n_bins: Number of equal-width probability bins in [0, 1]

    Returns:
        ece: Scalar ECE value (0.0 = perfectly calibrated)
        bin_accuracies: Mean accuracy in each bin
        bin_confidences: Mean confidence in each bin
        bin_counts: Number of samples in each bin
    """
    y_true = np.asarray(y_true)
    y_probs = np.asarray(y_probs)
    
    confidences = np.max(y_probs, axis=1)
    predictions = np.argmax(y_probs, axis=1)
    accuracies = (predictions == y_true).astype(float)
    
    bin_boundaries = np.linspace(0, 1, n_bins + 1)
    bin_accuracies = np.zeros(n_bins)
    bin_confidences = np.zeros(n_bins)
    bin_counts = np.zeros(n_bins, dtype=int)
    
    total_samples = len(y_true)
    ece = 0.0
    
    for i in range(n_bins):
        bin_lower = bin_boundaries[i]
        bin_upper = bin_boundaries[i + 1]
        
        # Include upper boundary on the last bin
        if i == n_bins - 1:
            in_bin = (confidences >= bin_lower) & (confidences <= bin_upper)
        else:
            in_bin = (confidences >= bin_lower) & (confidences < bin_upper)
            
        bin_count = np.sum(in_bin)
        bin_counts[i] = bin_count
        
        if bin_count > 0:
            bin_acc = np.mean(accuracies[in_bin])
            bin_conf = np.mean(confidences[in_bin])
            bin_accuracies[i] = bin_acc
            bin_confidences[i] = bin_conf
            ece += (bin_count / total_samples) * np.abs(bin_acc - bin_conf)
            
    return float(ece), bin_accuracies, bin_confidences, bin_counts

# ==============================================================================
# 2. TEMPERATURE SCALING FOR NEURAL NETWORKS
# ==============================================================================

class TemperatureScaler(nn.Module):
    """
    Post-processing temperature scaling for neural network classification logits.
    
    Learns a single scalar temperature parameter T > 0 on validation set logits:
        p_i = softmax(z_i / T)
        
    Temperature scaling is strictly monotonic (preserves class rankings and accuracy)
    while softening or sharpening over/under-confident logits to minimize NLL.
    """
    def __init__(self):
        super().__init__()
        # Initialize temperature slightly above 1.0 (neural nets typically overconfident)
        self.temperature = nn.Parameter(torch.ones(1) * 1.2)

    def forward(self, logits: torch.Tensor) -> torch.Tensor:
        """Scales logits by 1 / temperature."""
        temp = self.temperature.clamp(min=0.01, max=10.0)
        return logits / temp

    def fit(
        self,
        val_logits: Union[np.ndarray, torch.Tensor],
        val_labels: Union[np.ndarray, torch.Tensor],
        max_iter: int = 100,
        lr: float = 0.01
    ) -> "TemperatureScaler":
        """
        Tunes temperature parameter on validation logits using Cross-Entropy (NLL) loss.
        """
        if isinstance(val_logits, np.ndarray):
            val_logits_t = torch.tensor(val_logits, dtype=torch.float32)
        else:
            val_logits_t = val_logits.detach().float()
            
        if isinstance(val_labels, np.ndarray):
            val_labels_t = torch.tensor(val_labels, dtype=torch.long)
        else:
            val_labels_t = val_labels.detach().long()

        device = next(self.parameters()).device
        val_logits_t = val_logits_t.to(device)
        val_labels_t = val_labels_t.to(device)

        nll_criterion = nn.CrossEntropyLoss()
        
        # Optimize using L-BFGS for fast scalar parameter convergence
        optimizer = optim.LBFGS([self.temperature], lr=lr, max_iter=max_iter)

        def eval_loss():
            optimizer.zero_grad()
            scaled_logits = self.forward(val_logits_t)
            loss = nll_criterion(scaled_logits, val_labels_t)
            loss.backward()
            return loss

        optimizer.step(eval_loss)
        
        # Ensure temperature stays positive
        with torch.no_grad():
            self.temperature.clamp_(min=0.05, max=10.0)
            
        return self

    def predict_proba(self, logits: Union[np.ndarray, torch.Tensor]) -> np.ndarray:
        """Computes temperature-scaled softmax probabilities."""
        self.eval()
        if isinstance(logits, np.ndarray):
            logits_t = torch.tensor(logits, dtype=torch.float32)
        else:
            logits_t = logits.detach().float()
            
        device = next(self.parameters()).device
        logits_t = logits_t.to(device)
        
        with torch.no_grad():
            scaled = self.forward(logits_t)
            probs = torch.softmax(scaled, dim=-1).cpu().numpy()
        return probs

    def get_temperature(self) -> float:
        """Returns scalar temperature value."""
        return float(self.temperature.item())

    def save(self, file_path: Union[str, Path]):
        """Saves temperature scaling state."""
        torch.save({"temperature": self.temperature.data}, file_path)

    def load(self, file_path: Union[str, Path]):
        """Loads temperature scaling state."""
        state = torch.load(file_path, map_location="cpu")
        self.temperature.data = state["temperature"]
        return self

# ==============================================================================
# 3. ISOTONIC REGRESSION PROBABILITY CALIBRATOR
# ==============================================================================

class IsotonicProbabilityCalibrator:
    """
    Non-parametric multi-class probability calibrator using Isotonic Regression.
    
    Fits an independent isotonic model per class p_c -> P(y=c), then normalizes
    across classes to ensure outputs lie strictly on the probability simplex (sum to 1.0).
    Works on probabilities produced by any model (LightGBM, XGBoost, Neural Nets).
    """
    def __init__(self):
        self.calibrators: Dict[int, IsotonicRegression] = {}
        self.num_classes: Optional[int] = None

    def fit(self, val_probs: np.ndarray, val_labels: np.ndarray) -> "IsotonicProbabilityCalibrator":
        """
        Fits an isotonic regression calibrator for each class on validation probabilities.
        """
        val_probs = np.asarray(val_probs)
        val_labels = np.asarray(val_labels)
        self.num_classes = val_probs.shape[1]
        
        self.calibrators = {}
        for c in range(self.num_classes):
            iso = IsotonicRegression(y_min=1e-4, y_max=1.0 - 1e-4, out_of_bounds="clip")
            binary_y = (val_labels == c).astype(float)
            iso.fit(val_probs[:, c], binary_y)
            self.calibrators[c] = iso
            
        return self

    def predict_proba(self, probs: np.ndarray) -> np.ndarray:
        """
        Transforms raw probabilities through calibrated isotonic curves and renormalizes.
        """
        probs = np.asarray(probs)
        calibrated = np.zeros_like(probs)
        
        for c in range(self.num_classes):
            calibrated[:, c] = self.calibrators[c].predict(probs[:, c])
            
        # Clip to prevent zero / negative values
        calibrated = np.clip(calibrated, 1e-5, 1.0)
        
        # Simplex projection: re-normalize so each row sums to 1.0
        row_sums = calibrated.sum(axis=1, keepdims=True)
        calibrated = calibrated / row_sums
        return calibrated
