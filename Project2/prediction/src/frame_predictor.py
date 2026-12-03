"""Single-frame, action-conditioned future image predictor (no telemetry input)."""

from __future__ import annotations

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from Project2.SupervisedLearning.src import common

BUTTONS = tuple(common.DRIVING_BUTTONS)
BUTTON_BITS = {name: common.KEY_BITS[name] for name in BUTTONS}
MODEL_VERSION = "frame_predictor_unet_v1"


def encode_mask(mask):
    mask = int(mask)
    if mask < 0 or mask & ~common.DRIVING_MASK or common.is_ambiguous_mask(mask):
        raise ValueError(f"Unsupported or contradictory driving mask: {mask}")
    return np.asarray([(mask >> BUTTON_BITS[name]) & 1 for name in BUTTONS], dtype=np.float32)


def block(inputs, outputs):
    return nn.Sequential(nn.Conv2d(inputs, outputs, 3, padding=1), nn.ReLU(),
                         nn.Conv2d(outputs, outputs, 3, padding=1), nn.ReLU())


class FramePredictor(nn.Module):
    def __init__(self, width=16):
        super().__init__()
        self.width = width
        self.enc1 = block(1, width)
        self.enc2 = block(width, width * 2)
        self.enc3 = block(width * 2, width * 4)
        self.enc4 = block(width * 4, width * 8)
        self.action = nn.Sequential(nn.Linear(len(BUTTONS), 32), nn.ReLU(), nn.Linear(32, 32), nn.ReLU())
        self.fuse = block(width * 8 + 32, width * 8)
        self.dec3 = block(width * 12, width * 4)
        self.dec2 = block(width * 6, width * 2)
        self.dec1 = block(width * 3, width)
        self.output = nn.Conv2d(width, 1, 1)

    @staticmethod
    def up(x, skip):
        return torch.cat((F.interpolate(x, size=skip.shape[-2:], mode="bilinear", align_corners=False), skip), 1)

    def forward(self, image, action):
        e1 = self.enc1(image)
        e2 = self.enc2(F.avg_pool2d(e1, 2))
        e3 = self.enc3(F.avg_pool2d(e2, 2))
        e4 = self.enc4(F.avg_pool2d(e3, 2))
        a = self.action(action)[:, :, None, None].expand(-1, -1, *e4.shape[-2:])
        x = self.fuse(torch.cat((e4, a), 1))
        x = self.dec3(self.up(x, e3))
        x = self.dec2(self.up(x, e2))
        x = self.dec1(self.up(x, e1))
        return torch.sigmoid(self.output(x))


def load_predictor(path, device="cpu"):
    checkpoint = torch.load(path, map_location=device, weights_only=True)
    if (checkpoint["model_version"] != MODEL_VERSION
            or checkpoint["button_bits"] != BUTTON_BITS
            or checkpoint["image_shape"] != [160, 240]
            or checkpoint["horizon"] != 60):
        raise ValueError("Incompatible predictor checkpoint")
    model = FramePredictor(checkpoint["width"]).to(device)
    model.load_state_dict(checkpoint["state_dict"])
    return model.eval(), checkpoint


@torch.inference_mode()
def predict_1s(model, checkpoint, image_t, effective_mask):
    """Return float32 [160,240] in [0,1]; refuse actions absent from training."""
    if effective_mask not in checkpoint["supported_masks"]:
        raise ValueError(f"No trained coverage for mask {effective_mask}")
    image_t = np.asarray(image_t)
    if image_t.shape != (160, 240) or image_t.dtype != np.uint8:
        raise ValueError("Expected one uint8 grayscale image of shape (160,240)")
    device = next(model.parameters()).device
    image = torch.from_numpy(image_t.copy()).to(device).float()[None, None] / 255
    action = torch.from_numpy(encode_mask(effective_mask)).to(device)[None]
    model.eval()
    return model(image, action)[0, 0].cpu().numpy()
