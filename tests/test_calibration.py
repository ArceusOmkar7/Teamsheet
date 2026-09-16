import pytest
import numpy as np
import torch
import tempfile
from pathlib import Path
from src.models.calibration import compute_ece, TemperatureScaler, IsotonicProbabilityCalibrator

def test_compute_ece():
    """Verifies that ECE is zero for perfectly calibrated predictions and positive for overconfident ones."""
    # Perfect calibration synthetic case: 50% confidence predicting correct 50% of the time
    y_true = np.array([0, 1, 0, 1, 0, 1])
    probs_perfect = np.array([
        [0.5, 0.5],
        [0.5, 0.5],
        [0.5, 0.5],
        [0.5, 0.5],
        [0.5, 0.5],
        [0.5, 0.5]
    ])
    ece, accs, confs, counts = compute_ece(y_true, probs_perfect, n_bins=5)
    assert np.isclose(ece, 0.0, atol=1e-5), f"Expected near-zero ECE, got {ece}"
    
    # Overconfident wrong predictions: 99% confident but wrong half the time
    probs_overconfident = np.array([
        [0.99, 0.01],
        [0.99, 0.01],
        [0.99, 0.01],
        [0.01, 0.99],
        [0.01, 0.99],
        [0.99, 0.01] # 4 predict class 0, 2 predict class 1
    ])
    ece_over, _, _, _ = compute_ece(y_true, probs_overconfident, n_bins=5)
    assert ece_over > 0.1, f"Expected high ECE for miscalibrated model, got {ece_over}"

def test_temperature_scaler():
    """Verifies that TemperatureScaler learns a positive temperature, preserves order, and can be saved/loaded."""
    # Synthetic overconfident logits
    np.random.seed(42)
    torch.manual_seed(42)
    
    N = 200
    # True labels: 0, 1, 2
    y_val = np.random.choice([0, 1, 2], size=N)
    # Logits scaled high to simulate overconfidence
    logits = np.random.randn(N, 3) * 5.0
    
    scaler = TemperatureScaler()
    scaler.fit(logits, y_val, lr=0.1, max_iter=50)
    
    T = scaler.get_temperature()
    assert T > 0.05, f"Temperature should be positive, got {T}"
    
    scaled_probs = scaler.predict_proba(logits)
    assert scaled_probs.shape == (N, 3)
    assert (scaled_probs >= 0.0).all() and (scaled_probs <= 1.0).all()
    assert np.isclose(scaled_probs.sum(axis=1), 1.0, atol=1e-4).all()
    
    # Check monotonicity: argmax of scaled probs must match argmax of unscaled logits
    assert (np.argmax(scaled_probs, axis=1) == np.argmax(logits, axis=1)).all()
    
    # Test persistence (save/load)
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir) / "temp_scaler.pt"
        scaler.save(tmp_path)
        
        loaded = TemperatureScaler()
        loaded.load(tmp_path)
        assert np.isclose(loaded.get_temperature(), T, atol=1e-5)

def test_isotonic_calibrator():
    """Verifies that IsotonicProbabilityCalibrator outputs valid probability distributions summing to 1.0."""
    np.random.seed(42)
    N = 300
    y_val = np.random.choice([0, 1, 2], size=N)
    
    # Raw probabilities with Dirichlet
    raw_probs = np.random.dirichlet([1.0, 1.0, 1.0], size=N)
    
    calibrator = IsotonicProbabilityCalibrator()
    calibrator.fit(raw_probs, y_val)
    
    test_probs = np.random.dirichlet([1.0, 1.0, 1.0], size=50)
    calibrated_probs = calibrator.predict_proba(test_probs)
    
    assert calibrated_probs.shape == (50, 3)
    assert (calibrated_probs >= 0.0).all() and (calibrated_probs <= 1.0).all()
    assert np.isclose(calibrated_probs.sum(axis=1), 1.0, atol=1e-4).all()
