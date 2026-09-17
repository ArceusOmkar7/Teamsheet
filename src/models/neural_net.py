"""
src/models/neural_net.py
=========================
PyTorch Dual-MLP Architecture for Match and Player Prediction.

Contains two multi-task neural networks sharing the same modular backbone design:

  MatchMLP — predicts per-fixture:
    • Head 1: Match outcome logits (Home / Draw / Away) — 3-class CrossEntropy
    • Head 2: Expected goal difference (scalar) — HuberLoss

  PlayerMLP — predicts per-player-match:
    • Head 1: Performance / fantasy score (regression) — HuberLoss
    • Head 2: Expected minutes played (regression) — HuberLoss
    • Head 3: Goal involvement logit (binary) — BCEWithLogitsLoss

Both models share the same configurable backbone:
  [Linear → BatchNorm1d/LayerNorm → Activation → Dropout] × N layers

Also contains MatchDataset and PlayerDataset (PyTorch Dataset wrappers) used by
the DataLoader in train_nn_kfold.py.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader
import numpy as np
import pandas as pd
from typing import List, Dict, Tuple, Optional

# ==============================================================================
# 1. PYTORCH DATASETS
# ==============================================================================

class MatchDataset(Dataset):
    """PyTorch Dataset for match-level features and multi-task targets."""
    def __init__(self, X: np.ndarray, y_res: np.ndarray, y_gd: np.ndarray):
        self.X = torch.tensor(X, dtype=torch.float32)
        self.y_res = torch.tensor(y_res, dtype=torch.long)
        self.y_gd = torch.tensor(y_gd, dtype=torch.float32).unsqueeze(1)

    def __len__(self):
        return len(self.X)

    def __getitem__(self, idx):
        return self.X[idx], self.y_res[idx], self.y_gd[idx]

class PlayerDataset(Dataset):
    """PyTorch Dataset for player-level features and multi-task targets."""
    def __init__(self, X: np.ndarray, y_perf: np.ndarray, y_min: np.ndarray, y_gi: np.ndarray):
        self.X = torch.tensor(X, dtype=torch.float32)
        self.y_perf = torch.tensor(y_perf, dtype=torch.float32).unsqueeze(1)
        self.y_min = torch.tensor(y_min, dtype=torch.float32).unsqueeze(1)
        self.y_gi = torch.tensor(y_gi, dtype=torch.float32).unsqueeze(1)

    def __len__(self):
        return len(self.X)

    def __getitem__(self, idx):
        return self.X[idx], self.y_perf[idx], self.y_min[idx], self.y_gi[idx]

# ==============================================================================
# 2. ACTIVATION & NORMALIZATION BUILDERS
# ==============================================================================

def get_activation(act_name: str) -> nn.Module:
    act = act_name.lower()
    if act == "relu":
        return nn.ReLU()
    elif act == "gelu":
        return nn.GELU()
    elif act == "leakyrelu" or act == "leaky_relu":
        return nn.LeakyReLU(negative_slope=0.1)
    elif act == "silu" or act == "swish":
        return nn.SiLU()
    elif act == "mish":
        return nn.Mish()
    else:
        return nn.ReLU()

# ==============================================================================
# 3. MODULAR DUAL-MLP ARCHITECTURES
# ==============================================================================

class MatchMLP(nn.Module):
    """
    Modular Match Multi-Task MLP predicting:
    1. Match Outcome (Home / Draw / Away 3-class logits)
    2. Expected Goal Difference (Linear margin)
    """
    def __init__(
        self,
        input_dim: int = 47,
        hidden_dims: List[int] = [128, 64, 32],
        activation: str = "gelu",
        norm_type: str = "batchnorm",
        dropout: float = 0.2,
    ):
        super().__init__()
        
        layers = []
        in_d = input_dim
        
        for h_d in hidden_dims:
            layers.append(nn.Linear(in_d, h_d))
            if norm_type.lower() == "batchnorm":
                layers.append(nn.BatchNorm1d(h_d))
            elif norm_type.lower() == "layernorm":
                layers.append(nn.LayerNorm(h_d))
            layers.append(get_activation(activation))
            if dropout > 0.0:
                layers.append(nn.Dropout(dropout))
            in_d = h_d
            
        self.backbone = nn.Sequential(*layers)
        
        # Multi-task output heads
        self.head_outcome = nn.Linear(in_d, 3)     # Logits for H, D, A
        self.head_goal_diff = nn.Linear(in_d, 1)   # Goal difference scalar

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        feat = self.backbone(x)
        logits = self.head_outcome(feat)
        goal_diff = self.head_goal_diff(feat)
        return logits, goal_diff

    def predict_proba(self, x: torch.Tensor) -> np.ndarray:
        self.eval()
        with torch.no_grad():
            logits, _ = self.forward(x)
            probs = F.softmax(logits, dim=-1).cpu().numpy()
        return probs

class PlayerMLP(nn.Module):
    """
    Modular Player Multi-Task MLP predicting:
    1. Player Performance / Fantasy Score (Regression)
    2. Expected Minutes Played (Regression)
    3. Goal Involvement Probability (Binary Logits)
    """
    def __init__(
        self,
        input_dim: int = 52,
        hidden_dims: List[int] = [128, 64, 32],
        activation: str = "gelu",
        norm_type: str = "batchnorm",
        dropout: float = 0.2,
    ):
        super().__init__()
        
        layers = []
        in_d = input_dim
        
        for h_d in hidden_dims:
            layers.append(nn.Linear(in_d, h_d))
            if norm_type.lower() == "batchnorm":
                layers.append(nn.BatchNorm1d(h_d))
            elif norm_type.lower() == "layernorm":
                layers.append(nn.LayerNorm(h_d))
            layers.append(get_activation(activation))
            if dropout > 0.0:
                layers.append(nn.Dropout(dropout))
            in_d = h_d
            
        self.backbone = nn.Sequential(*layers)
        
        # Multi-task heads
        self.head_perf = nn.Linear(in_d, 1)   # Performance score
        self.head_min = nn.Linear(in_d, 1)    # Expected minutes
        self.head_gi = nn.Linear(in_d, 1)     # Goal involvement logit

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        feat = self.backbone(x)
        perf = self.head_perf(feat)
        mins = self.head_min(feat)
        gi_logit = self.head_gi(feat)
        return perf, mins, gi_logit

# ==============================================================================
# 4. DISCRETE GOAL MARGIN ORDINAL ARCHITECTURE (PHASE 5C SOTA)
# ==============================================================================

def map_gd_to_7class(gd_array: np.ndarray) -> np.ndarray:
    """Clips goal difference to [-3, +3] and shifts to class index [0..6]."""
    clipped = np.clip(np.round(gd_array), -3, 3)
    return (clipped + 3).astype(int)

class MatchOrdinalNet(nn.Module):
    """
    Modern Multi-Task Tabular Neural Network predicting:
      1. Outcome logits (H, D, A)
      2. 7-Class discrete margin logits: [-3, -2, -1, 0, +1, +2, +3]
    Couples margin class 3 (0 diff) explicitly to Draw prediction.
    """
    def __init__(self, input_dim: int = 61, hidden_dim: int = 64, dropout: float = 0.25):
        super().__init__()
        self.backbone = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.LayerNorm(hidden_dim // 2),
            nn.GELU(),
            nn.Dropout(dropout)
        )
        self.head_outcome = nn.Linear(hidden_dim // 2, 3)
        self.head_margin = nn.Linear(hidden_dim // 2, 7) # 7 margin classes

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        feat = self.backbone(x)
        logits_1x2 = self.head_outcome(feat)
        logits_margin = self.head_margin(feat)
        return logits_1x2, logits_margin

    def predict_proba(self, x: torch.Tensor) -> np.ndarray:
        self.eval()
        with torch.no_grad():
            logits, _ = self.forward(x)
            probs = F.softmax(logits, dim=-1).cpu().numpy()
        return probs
