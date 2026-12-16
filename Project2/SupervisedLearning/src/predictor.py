"""One-second future-frame predictor.

Input: the current grayscale frame (160x240) plus the held key mask.
Output: a single, clean predicted grayscale frame at ``t + HORIZON``
(``HORIZON = 60`` emulator updates, about 1.005 s).

The model is deterministic: one forward pass returns exactly one image. There
is no sampling, no MC dropout and no ensemble averaging, so the result is one
crisp image rather than a blurred mean of many hypotheses. Skip connections
keep the prediction close to the current frame while the action-conditioned
bottleneck lets ``A``, ``A+Left`` and ``A+Right`` produce different futures.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from . import common

HORIZON = 60
ACTION_DIM = len(common.DRIVING_BUTTONS)


def encode_mask(mask: int) -> np.ndarray:
    """Return a multi-hot vector over ``DRIVING_BUTTONS`` for one key mask."""
    vector = np.zeros(ACTION_DIM, dtype=np.float32)
    mask = int(mask)
    for index, button in enumerate(common.DRIVING_BUTTONS):
        if mask & (1 << common.KEY_BITS[button]):
            vector[index] = 1.0
    return vector


def masks_to_tensor(masks, device) -> torch.Tensor:
    vectors = np.stack([encode_mask(mask) for mask in masks])
    return torch.as_tensor(vectors, dtype=torch.float32, device=device)


class _Block(nn.Module):
    def __init__(self, in_channels, out_channels, kernel, stride):
        super().__init__()
        self.conv = nn.Conv2d(
            in_channels, out_channels, kernel, stride, kernel // 2
        )

    def forward(self, x):
        return F.relu(self.conv(x))


class _Down(nn.Module):
    def __init__(self, in_channels, out_channels):
        super().__init__()
        self.conv = nn.Conv2d(in_channels, out_channels, 4, 2, 1)

    def forward(self, x):
        return F.relu(self.conv(x))


class _Up(nn.Module):
    def __init__(self, up_channels, skip_channels, out_channels):
        super().__init__()
        self.conv = nn.Conv2d(
            up_channels + skip_channels, out_channels, 3, 1, 1
        )

    def forward(self, x, skip):
        x = F.interpolate(
            x, size=skip.shape[-2:], mode="bilinear", align_corners=False
        )
        return F.relu(self.conv(torch.cat([x, skip], dim=1)))


class FramePredictor(nn.Module):
    def __init__(self, in_channels=1, out_channels=1,
                 action_dim=ACTION_DIM, base=32, conditional=True):
        super().__init__()
        self.action_dim = int(action_dim)
        self.base = int(base)
        self.conditional = bool(conditional)
        self.e1 = _Block(in_channels, base, 3, 1)        # 160 x 240
        self.e2 = _Down(base, base * 2)                  # 80 x 120
        self.e3 = _Down(base * 2, base * 4)              # 40 x 60
        self.e4 = _Down(base * 4, base * 8)              # 20 x 30
        self.e5 = _Down(base * 8, base * 8)              # 10 x 15

        if self.conditional:
            self.action_head = nn.Sequential(
                nn.Linear(self.action_dim, base * 4),
                nn.ReLU(inplace=True),
                nn.Linear(base * 4, base * 8),
                nn.ReLU(inplace=True),
            )
            bottleneck_in = base * 16
        else:
            self.action_head = None
            bottleneck_in = base * 8
        self.bottleneck = _Block(bottleneck_in, base * 8, 3, 1)

        self.d4 = _Up(base * 8, base * 8, base * 8)      # 20 x 30
        self.d3 = _Up(base * 8, base * 4, base * 4)      # 40 x 60
        self.d2 = _Up(base * 4, base * 2, base * 2)      # 80 x 120
        self.d1 = _Up(base * 2, base, base)              # 160 x 240
        self.out = nn.Conv2d(base, out_channels, 3, 1, 1)

    def forward(self, image: torch.Tensor, action: torch.Tensor) -> torch.Tensor:
        if image.ndim == 3:
            image = image.unsqueeze(1)
        s1 = self.e1(image)
        s2 = self.e2(s1)
        s3 = self.e3(s2)
        s4 = self.e4(s3)
        s5 = self.e5(s4)

        if self.conditional:
            if action is None:
                raise ValueError("conditional predictor needs an action vector")
            embedding = self.action_head(action)
            embedding = embedding[:, :, None, None].expand(
                -1, -1, s5.shape[-2], s5.shape[-1]
            )
            bridge = self.bottleneck(torch.cat([s5, embedding], dim=1))
        else:
            bridge = self.bottleneck(s5)

        d = self.d4(bridge, s4)
        d = self.d3(d, s3)
        d = self.d2(d, s2)
        d = self.d1(d, s1)
        # Residual prediction: start from the sharp current frame and only add
        # a bounded per-pixel change. At init sigmoid(out)=0.5, so the delta is
        # zero and the prediction is exactly the current image.
        delta = (torch.sigmoid(self.out(d)) - 0.5) * 1.0
        return (image + delta).clamp(0.0, 1.0)


def predict_1s(model: FramePredictor, image_t, mask: int,
               device="cpu") -> np.ndarray:
    """Predict the t+60 frame from a uint8 ``[160,240]`` frame and key mask.

    Returns a uint8 ``[160,240]`` array in 0-255 (a single crisp image).
    """
    model.eval()
    tensor = torch.as_tensor(
        np.array(image_t, dtype=np.uint8, copy=True),
        dtype=torch.float32, device=device,
    ).div_(255.0).unsqueeze_(0).unsqueeze_(0)
    action = masks_to_tensor([mask], device) if model.conditional else None
    with torch.no_grad():
        prediction = model(tensor, action).squeeze(0).squeeze(0)
    frame = prediction.clamp(0.0, 1.0).mul_(255.0).round_()
    return frame.to(dtype=torch.uint8).cpu().numpy()


def build_checkpoint(model, training: dict, metrics: dict,
                     split: dict, horizon=HORIZON) -> dict:
    return {
        "format": "frame_predictor_v1",
        "model_state": {
            key: value.detach().cpu() for key, value in model.state_dict().items()
        },
        "action_bits": dict(common.KEY_BITS),
        "driving_buttons": list(common.DRIVING_BUTTONS),
        "action_dim": int(model.action_dim),
        "base": int(model.base),
        "conditional": bool(model.conditional),
        "horizon": int(horizon),
        "fps": float(common.FPS),
        "observation_shape": list(common.OBSERVATION_SHAPE),
        "normalization": "uint8_div_255",
        "training": training,
        "metrics": metrics,
        "split": split,
    }


def save_checkpoint(path, payload: dict) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    torch.save(payload, temporary)
    temporary.replace(path)
    return path


def load_checkpoint(path, device="cpu"):
    payload = torch.load(path, map_location=device)
    if payload.get("format") != "frame_predictor_v1":
        raise ValueError(f"{path} is not a frame predictor checkpoint")
    model = FramePredictor(
        action_dim=int(payload.get("action_dim", ACTION_DIM)),
        base=int(payload.get("base", 32)),
        conditional=bool(payload.get("conditional", True)),
    )
    model.load_state_dict(payload["model_state"])
    model.to(device)
    model.eval()
    return model, payload
