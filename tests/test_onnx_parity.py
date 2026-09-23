"""
tests/test_onnx_parity.py
==========================
Numerical parity and latency validation for ONNX Runtime acceleration.
"""

import time
import pytest
import numpy as np
import torch

from src.utils.config import MODELS_DIR
from src.models.neural_net import MatchOrdinalNet, PlayerMLP
from src.models.onnx_inference import (
    OnnxMatchPredictor,
    OnnxPlayerPredictor,
    export_match_ordinal_net_to_onnx,
    export_player_mlp_to_onnx
)


def test_match_ordinal_net_onnx_parity():
    """Verifies numerical parity between PyTorch MatchOrdinalNet and ONNX Runtime."""
    onnx_path = MODELS_DIR / "match_ordinal_net.onnx"
    pt_path = MODELS_DIR / "ordinal_net_production.pt"

    assert onnx_path.exists(), "match_ordinal_net.onnx must exist"
    
    # Load PyTorch model
    pt_model = MatchOrdinalNet(input_dim=61)
    if pt_path.exists():
        state = torch.load(pt_path, map_location="cpu", weights_only=True)
        pt_model.load_state_dict(state)
    pt_model.eval()

    # Load ONNX session
    onnx_predictor = OnnxMatchPredictor(onnx_path=onnx_path, fallback_pt_path=pt_path, input_dim=61)
    assert onnx_predictor.session is not None, "ONNX session failed to initialize"

    # Test random batch
    np.random.seed(42)
    X = np.random.randn(8, 61).astype(np.float32)

    with torch.no_grad():
        pt_logits, pt_margin = pt_model(torch.tensor(X))
        pt_probs = torch.softmax(pt_logits, dim=-1).cpu().numpy()

    onnx_probs = onnx_predictor.predict_proba(X)
    onnx_logits, onnx_margin = onnx_predictor.predict_logits(X)

    # Assert parity < 1e-4
    max_logit_diff = np.max(np.abs(pt_logits.numpy() - onnx_logits))
    max_prob_diff = np.max(np.abs(pt_probs - onnx_probs))
    max_margin_diff = np.max(np.abs(pt_margin.numpy() - onnx_margin))

    assert max_logit_diff < 1e-4, f"Logit diff exceeded threshold: {max_logit_diff}"
    assert max_prob_diff < 1e-4, f"Prob diff exceeded threshold: {max_prob_diff}"
    assert max_margin_diff < 1e-4, f"Margin diff exceeded threshold: {max_margin_diff}"

    # Simplex sum to 1.0
    for p in onnx_probs:
        assert np.isclose(np.sum(p), 1.0, atol=1e-5)


def test_player_mlp_onnx_parity():
    """Verifies numerical parity between PyTorch PlayerMLP and ONNX Runtime."""
    onnx_path = MODELS_DIR / "player_mlp.onnx"
    pt_path = MODELS_DIR / "player_mlp.pt"

    assert onnx_path.exists(), "player_mlp.onnx must exist"

    state = torch.load(pt_path, map_location="cpu", weights_only=True)
    input_dim = state["backbone.0.weight"].shape[1]

    pt_model = PlayerMLP(input_dim=input_dim)
    pt_model.load_state_dict(state)
    pt_model.eval()

    onnx_predictor = OnnxPlayerPredictor(onnx_path=onnx_path, fallback_pt_path=pt_path, input_dim=input_dim)
    assert onnx_predictor.session is not None

    np.random.seed(42)
    X = np.random.randn(12, input_dim).astype(np.float32)

    with torch.no_grad():
        pt_perf, pt_mins, pt_gi = pt_model(torch.tensor(X))
        pt_perf_np = pt_perf.numpy().flatten()
        pt_mins_np = np.clip(pt_mins.numpy().flatten(), 0.0, 90.0)
        pt_gi_np = torch.sigmoid(pt_gi).numpy().flatten() * 100.0

    onnx_perf, onnx_mins, onnx_gi = onnx_predictor.predict(X)

    assert np.max(np.abs(pt_perf_np - onnx_perf)) < 1e-4
    assert np.max(np.abs(pt_mins_np - onnx_mins)) < 1e-4
    assert np.max(np.abs(pt_gi_np - onnx_gi)) < 1e-4

    # Range checks
    assert np.all((onnx_mins >= 0.0) & (onnx_mins <= 90.0))
    assert np.all((onnx_gi >= 0.0) & (onnx_gi <= 100.0))


def test_onnx_inference_latency():
    """Verifies that ONNX inference runs in under 5ms per fixture."""
    onnx_path = MODELS_DIR / "match_ordinal_net.onnx"
    onnx_predictor = OnnxMatchPredictor(onnx_path=onnx_path, input_dim=61)
    
    X = np.random.randn(1, 61).astype(np.float32)
    
    # Warmup
    for _ in range(10):
        _ = onnx_predictor.predict_proba(X)
        
    t0 = time.perf_counter()
    iterations = 100
    for _ in range(iterations):
        _ = onnx_predictor.predict_proba(X)
    t1 = time.perf_counter()
    
    avg_latency_ms = ((t1 - t0) / iterations) * 1000.0
    assert avg_latency_ms < 5.0, f"Inference latency too slow: {avg_latency_ms:.2f}ms"
