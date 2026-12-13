"""Binary normal/recover state head on frozen V8 features."""

from __future__ import annotations

from pathlib import Path

import torch
import torch.nn as nn

STATE_FORMAT = "state_head_v1"
FEATURE_DIM = 3072


class StateHead(nn.Module):
    def __init__(self, input_dim: int = FEATURE_DIM * 2, hidden: int = 256,
                 dropout: float = 0.2):
        super().__init__()
        self.input_dim = int(input_dim)
        self.net = nn.Sequential(
            nn.LayerNorm(self.input_dim),
            nn.Linear(self.input_dim, hidden),
            nn.ReLU(inplace=True),
            nn.Dropout(dropout),
            nn.Linear(hidden, hidden // 2),
            nn.ReLU(inplace=True),
            nn.Linear(hidden // 2, 2),
        )

    def forward(self, features: torch.Tensor) -> torch.Tensor:
        return self.net(features)


def load_state_head(path: str | Path, device="cpu"):
    payload = torch.load(Path(path), map_location=device)
    if payload.get("format") != STATE_FORMAT:
        raise ValueError(f"{path} is not a {STATE_FORMAT} checkpoint")
    model = StateHead(
        input_dim=int(payload["input_dim"]),
        hidden=int(payload["hidden"]),
        dropout=float(payload.get("dropout", 0.2)),
    )
    model.load_state_dict(payload["model_state"])
    model.to(device)
    model.eval()
    return model, payload
