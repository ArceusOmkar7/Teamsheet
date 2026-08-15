import pytest
import torch
import numpy as np
from src.models.neural_net import MatchMLP, PlayerMLP, get_activation

def test_activation_builders():
    """Verifies all activation function builders."""
    for act in ["relu", "gelu", "silu", "leakyrelu"]:
        m = get_activation(act)
        assert isinstance(m, torch.nn.Module)

def test_match_mlp_forward_and_backward():
    """Verifies MatchMLP forward pass, output shapes, and gradient flow."""
    model = MatchMLP(
        input_dim=47,
        hidden_dims=[128, 64, 32],
        activation="gelu",
        norm_type="batchnorm",
        dropout=0.2
    )
    x = torch.randn(16, 47)
    logits, pred_gd = model(x)
    
    assert logits.shape == (16, 3), f"Expected logits shape (16, 3), got {logits.shape}"
    assert pred_gd.shape == (16, 1), f"Expected pred_gd shape (16, 1), got {pred_gd.shape}"
    
    # Test backward pass
    loss = logits.sum() + pred_gd.sum()
    loss.backward()
    for param in model.parameters():
        assert param.grad is not None, "Gradient is None!"

def test_player_mlp_forward_and_backward():
    """Verifies PlayerMLP forward pass, multi-task output shapes, and gradient flow."""
    model = PlayerMLP(
        input_dim=52,
        hidden_dims=[128, 64, 32],
        activation="silu",
        norm_type="layernorm",
        dropout=0.2
    )
    x = torch.randn(32, 52)
    perf, mins, gi = model(x)
    
    assert perf.shape == (32, 1)
    assert mins.shape == (32, 1)
    assert gi.shape == (32, 1)
    
    loss = perf.sum() + mins.sum() + gi.sum()
    loss.backward()
    for param in model.parameters():
        assert param.grad is not None, "Gradient is None!"
