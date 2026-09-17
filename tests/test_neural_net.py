"""
tests/test_neural_net.py
=========================
Unit tests for MatchMLP and PlayerMLP architectures in src/models/neural_net.py.

Verifies:
  - All activation function builders produce valid nn.Module objects
  - Forward pass output shapes are correct for both models
  - Backward pass fills all parameter gradients
  - BatchNorm and LayerNorm variants work without error
  - Batch-size-1 edge case works in eval mode (no BatchNorm running-stat issue)
  - predict_proba outputs form a valid probability simplex
  - Temperature scaling integration: calibrated outputs are still valid probs
"""

import pytest
import torch
import numpy as np
from src.models.neural_net import MatchMLP, PlayerMLP, get_activation
from src.models.calibration import TemperatureScaler


# ---------------------------------------------------------------------------
# Activation Builders
# ---------------------------------------------------------------------------

def test_activation_builders_all_variants():
    """All five supported activations should produce valid nn.Module instances."""
    for act in ["relu", "gelu", "silu", "leakyrelu", "mish"]:
        m = get_activation(act)
        assert isinstance(m, torch.nn.Module), f"Expected nn.Module for '{act}'"
        # Verify the module runs on a tensor
        x = torch.randn(4, 8)
        out = m(x)
        assert out.shape == (4, 8)

def test_activation_unknown_falls_back_to_relu():
    """Unknown activation name should silently fall back to ReLU."""
    m = get_activation("totally_unknown_activation")
    assert isinstance(m, torch.nn.ReLU)


# ---------------------------------------------------------------------------
# MatchMLP
# ---------------------------------------------------------------------------

def test_match_mlp_forward_and_backward():
    """Verifies MatchMLP forward pass, output shapes, and gradient flow."""
    model = MatchMLP(input_dim=47, hidden_dims=[128, 64, 32], activation="gelu",
                     norm_type="batchnorm", dropout=0.2)
    x = torch.randn(16, 47)
    logits, pred_gd = model(x)

    assert logits.shape == (16, 3)
    assert pred_gd.shape == (16, 1)

    loss = logits.sum() + pred_gd.sum()
    loss.backward()
    for param in model.parameters():
        assert param.grad is not None, "Gradient is None!"

def test_match_mlp_layernorm_variant():
    """LayerNorm path should produce the same output shapes as BatchNorm path."""
    model = MatchMLP(input_dim=30, hidden_dims=[64, 32], activation="silu",
                     norm_type="layernorm", dropout=0.1)
    x = torch.randn(8, 30)
    logits, pred_gd = model(x)
    assert logits.shape == (8, 3)
    assert pred_gd.shape == (8, 1)

def test_match_mlp_batch_size_1_in_eval_mode():
    """BatchNorm fails for batch=1 in training mode; eval mode must work."""
    model = MatchMLP(input_dim=47, hidden_dims=[128, 64, 32], activation="gelu",
                     norm_type="batchnorm", dropout=0.2)
    model.eval()
    x = torch.randn(1, 47)
    with torch.no_grad():
        logits, pred_gd = model(x)
    assert logits.shape == (1, 3)
    assert pred_gd.shape == (1, 1)

def test_match_mlp_predict_proba_simplex():
    """predict_proba must output valid probability distributions summing to 1.0."""
    model = MatchMLP(input_dim=47)
    model.eval()
    x = torch.randn(32, 47)
    probs = model.predict_proba(x)
    assert probs.shape == (32, 3)
    assert (probs >= 0.0).all() and (probs <= 1.0).all()
    assert np.isclose(probs.sum(axis=1), 1.0, atol=1e-5).all()

def test_match_mlp_temperature_scaling_integration():
    """Calibrated MatchMLP output should still be a valid probability simplex."""
    torch.manual_seed(0)
    model = MatchMLP(input_dim=20, hidden_dims=[32, 16])
    model.eval()

    # Generate synthetic "validation" data
    X_val = torch.randn(50, 20)
    y_val = torch.randint(0, 3, (50,))
    with torch.no_grad():
        logits_val, _ = model(X_val)

    # Fit temperature scaler
    scaler = TemperatureScaler()
    scaler.fit(logits_val.numpy(), y_val.numpy())

    # Check calibrated probabilities are valid
    cal_probs = scaler.predict_proba(logits_val.numpy())
    assert cal_probs.shape == (50, 3)
    assert np.isclose(cal_probs.sum(axis=1), 1.0, atol=1e-5).all()
    assert (cal_probs >= 0).all() and (cal_probs <= 1).all()

def test_match_mlp_all_activations_produce_valid_shapes():
    """All five activations should produce identical output shapes."""
    for act in ["relu", "gelu", "silu", "leakyrelu", "mish"]:
        model = MatchMLP(input_dim=47, activation=act)
        model.eval()
        x = torch.randn(8, 47)
        with torch.no_grad():
            logits, pred_gd = model(x)
        assert logits.shape == (8, 3), f"Shape error with activation '{act}'"
        assert pred_gd.shape == (8, 1), f"Shape error with activation '{act}'"


# ---------------------------------------------------------------------------
# PlayerMLP
# ---------------------------------------------------------------------------

def test_player_mlp_forward_and_backward():
    """Verifies PlayerMLP forward pass, multi-task output shapes, and gradient flow."""
    model = PlayerMLP(input_dim=52, hidden_dims=[128, 64, 32], activation="silu",
                      norm_type="layernorm", dropout=0.2)
    x = torch.randn(32, 52)
    perf, mins, gi = model(x)

    assert perf.shape == (32, 1)
    assert mins.shape == (32, 1)
    assert gi.shape == (32, 1)

    loss = perf.sum() + mins.sum() + gi.sum()
    loss.backward()
    for param in model.parameters():
        assert param.grad is not None, "Gradient is None!"

def test_player_mlp_batch_size_1_in_eval_mode():
    """Batch size 1 must not crash in eval mode with BatchNorm."""
    model = PlayerMLP(input_dim=52, norm_type="batchnorm")
    model.eval()
    x = torch.randn(1, 52)
    with torch.no_grad():
        perf, mins, gi = model(x)
    assert perf.shape == (1, 1)
    assert mins.shape == (1, 1)
    assert gi.shape == (1, 1)

def test_player_mlp_gi_logit_range():
    """Goal involvement head outputs raw logits (not sigmoid) — can be any real value."""
    model = PlayerMLP(input_dim=52)
    model.eval()
    x = torch.randn(16, 52)
    with torch.no_grad():
        _, _, gi_logit = model(x)
    # Raw logit can be any real — sigmoid in inference gives [0, 1]
    import torch.nn.functional as F
    gi_prob = torch.sigmoid(gi_logit)
    assert (gi_prob >= 0.0).all() and (gi_prob <= 1.0).all()


# ---------------------------------------------------------------------------
# MatchOrdinalNet (Phase 5C SOTA)
# ---------------------------------------------------------------------------

def test_match_ordinal_net_forward_and_backward():
    """Verifies MatchOrdinalNet forward pass, output shapes, and gradient flow."""
    from src.models.neural_net import MatchOrdinalNet
    model = MatchOrdinalNet(input_dim=61, hidden_dim=64, dropout=0.25)
    x = torch.randn(8, 61)
    logits_1x2, logits_margin = model(x)
    assert logits_1x2.shape == (8, 3)
    assert logits_margin.shape == (8, 7)
    
    loss = logits_1x2.sum() + logits_margin.sum()
    loss.backward()
    for param in model.parameters():
        assert param.grad is not None

def test_match_ordinal_net_predict_proba():
    """predict_proba must output a valid probability simplex."""
    from src.models.neural_net import MatchOrdinalNet
    model = MatchOrdinalNet(input_dim=61, hidden_dim=64)
    model.eval()
    x = torch.randn(16, 61)
    probs = model.predict_proba(x)
    assert probs.shape == (16, 3)
    assert (probs >= 0.0).all() and (probs <= 1.0).all()
    assert np.isclose(probs.sum(axis=1), 1.0, atol=1e-5).all()

def test_map_gd_to_7class():
    """Verifies discrete margin mapping from [-inf, inf] into [0..6]."""
    from src.models.neural_net import map_gd_to_7class
    gd = np.array([-5.0, -3.0, -1.0, 0.0, 1.0, 3.0, 5.0])
    mapped = map_gd_to_7class(gd)
    expected = np.array([0, 0, 2, 3, 4, 6, 6])
    np.testing.assert_array_equal(mapped, expected)

