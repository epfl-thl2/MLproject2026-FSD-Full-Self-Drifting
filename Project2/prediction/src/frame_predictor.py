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
RESIDUAL_MODEL_VERSION = "frame_predictor_unet_residual_v1"
# Same function as F.interpolate(bilinear, align_corners=False), computed as two
# fixed matrix products. CUDA's deterministic bilinear backward is ~30x slower;
# matmul backward is deterministic and fast. Parameters are unchanged, so old
# checkpoints load as before (outputs agree to float rounding, not bitwise).
UPSAMPLE = "separable_matmul_bilinear_v1"
_INTERPOLATION = {}


def interpolation_matrix(size_in, size_out, device, dtype):
    """[size_out, size_in] weights matching PyTorch bilinear, align_corners=False."""
    key = (size_in, size_out, str(device), dtype)
    if key not in _INTERPOLATION:
        _INTERPOLATION[key] = _build_matrix(size_in, size_out, device, dtype)
    return _INTERPOLATION[key]


def _build_matrix(size_in, size_out, device, dtype):
    # Built outside inference mode so a matrix first cached during evaluation
    # can still be saved for backward in later training.
    with torch.inference_mode(False), torch.no_grad():
        source = ((torch.arange(size_out, dtype=torch.float64) + 0.5) * (size_in / size_out) - 0.5).clamp_min(0)
        low = source.floor().long().clamp_max(size_in - 1)
        high = (low + 1).clamp_max(size_in - 1)
        weight = source - low
        matrix = torch.zeros(size_out, size_in, dtype=torch.float64)
        rows = torch.arange(size_out)
        matrix.index_put_((rows, low), 1 - weight, accumulate=True)
        matrix.index_put_((rows, high), weight, accumulate=True)
        return matrix.to(device=device, dtype=dtype)


def bilinear_resize(x, size):
    rows = interpolation_matrix(x.shape[-2], size[0], x.device, x.dtype)
    cols = interpolation_matrix(x.shape[-1], size[1], x.device, x.dtype)
    return torch.matmul(torch.matmul(rows, x), cols.transpose(0, 1))


def encode_mask(mask):
    mask = int(mask)
    if mask < 0 or mask & ~common.DRIVING_MASK or common.is_ambiguous_mask(mask):
        raise ValueError(f"Unsupported or contradictory driving mask: {mask}")
    return np.asarray([(mask >> BUTTON_BITS[name]) & 1 for name in BUTTONS], dtype=np.float32)


def block(inputs, outputs):
    return nn.Sequential(nn.Conv2d(inputs, outputs, 3, padding=1), nn.ReLU(),
                         nn.Conv2d(outputs, outputs, 3, padding=1), nn.ReLU())


class FramePredictor(nn.Module):
    def __init__(self, width=16, output_mode="direct"):
        super().__init__()
        if output_mode not in ("direct", "residual"):
            raise ValueError(f"Unknown output mode: {output_mode}")
        self.output_mode = output_mode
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
        if output_mode == "residual":
            nn.init.zeros_(self.output.weight)
            nn.init.zeros_(self.output.bias)

    @staticmethod
    def up(x, skip):
        return torch.cat((bilinear_resize(x, skip.shape[-2:]), skip), 1)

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
        delta_or_logits = self.output(x)
        if self.output_mode == "residual":
            return (image + delta_or_logits).clamp(0, 1)
        return torch.sigmoid(delta_or_logits)


def load_predictor(path, device="cpu"):
    checkpoint = torch.load(path, map_location=device, weights_only=True)
    mode = checkpoint.get("output_mode", "direct")
    versions = {"direct": MODEL_VERSION, "residual": RESIDUAL_MODEL_VERSION}
    if (mode not in versions or checkpoint["model_version"] != versions[mode]
            or checkpoint["button_bits"] != BUTTON_BITS
            or checkpoint["image_shape"] != [160, 240]
            or checkpoint["horizon"] != 60):
        raise ValueError("Incompatible predictor checkpoint")
    model = FramePredictor(checkpoint["width"], output_mode=mode).to(device)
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
