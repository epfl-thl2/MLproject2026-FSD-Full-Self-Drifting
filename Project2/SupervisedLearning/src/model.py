"""Single-frame grayscale CNN used by the behavior-cloning controller."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

from . import common


class BehaviorCloningCNN(nn.Module):
    """One grayscale frame in, one driving key-combination class out.

    The convolutional trunk matches the project's existing single-channel CNN.
    There is no value head, no action history and no telemetry input: this is
    the first version described in the plan.
    """

    def __init__(self, n_classes: int,
                 input_shape=common.OBSERVATION_SHAPE,
                 features_dim: int = 512,
                 dropout: float = 0.05):
        super().__init__()
        if n_classes < 2:
            raise ValueError("n_classes must be at least 2")
        height, width = input_shape
        self.n_classes = int(n_classes)
        self.features = nn.Sequential(
            nn.Conv2d(1, 32, kernel_size=8, stride=4),
            nn.ReLU(inplace=True),
            nn.Conv2d(32, 64, kernel_size=4, stride=2),
            nn.ReLU(inplace=True),
            nn.Conv2d(64, 64, kernel_size=3, stride=1),
            nn.ReLU(inplace=True),
            nn.AdaptiveAvgPool2d((6, 8)),
            nn.Flatten(),
        )
        with torch.no_grad():
            flattened = self.features(torch.zeros(1, 1, height, width)).shape[1]
        self.classifier = nn.Sequential(
            nn.Linear(flattened, features_dim),
            nn.ReLU(inplace=True),
            nn.Dropout(dropout),
            nn.Linear(features_dim, self.n_classes),
        )

    def forward(self, observation: torch.Tensor) -> torch.Tensor:
        if observation.ndim == 3:
            observation = observation.unsqueeze(1)
        return self.classifier(self.features(observation))


@torch.inference_mode()
def logits_on_frames(network, frames):
    """Shared driver/evaluator inference: native uint8 frames, normalized once.

    A single [160,240] image or a batch [N,160,240] is accepted. Floating
    inputs are rejected so normalized predictions cannot be divided twice.
    Returns [N,classes] logits before any driving steering limiter.
    """
    frames = np.asarray(frames)
    if frames.dtype != np.uint8 or frames.ndim not in (2, 3):
        raise ValueError("Policy input must be uint8 [160,240] or [N,160,240]")
    if frames.shape[-2:] != tuple(common.OBSERVATION_SHAPE):
        raise ValueError("Policy input must preserve the native full frame")
    if frames.ndim == 2:
        frames = frames[None]
    if not len(frames):
        raise ValueError("Empty policy batch")
    network.eval()
    device = next(network.parameters()).device
    tensor = torch.from_numpy(np.ascontiguousarray(frames)).to(device=device, dtype=torch.float32)
    return network(tensor.div_(255.0).unsqueeze_(1))


def load_weights_for_finetune(model, payload, new_class_masks):
    """Load an existing checkpoint into a model with a possibly larger head.

    Class indices are derived from sorted key masks.  Adding a correction class
    can insert a new mask in the middle, so copying the final layer row-by-row by
    mask (not by index) is required.  New classes start with zero logits and are
    learned during fine-tuning; every existing class keeps its old weights.
    """
    old_masks = [int(mask) for mask in payload.get("class_masks", [])]
    if not old_masks:
        raise ValueError("Checkpoint has no class_masks table")
    old_index = {mask: index for index, mask in enumerate(old_masks)}
    new_masks = [int(mask) for mask in new_class_masks]
    state = payload.get("model_state")
    if not state:
        raise ValueError("Checkpoint has no model_state")
    target = model.state_dict()
    new_state = {}
    for key, value in state.items():
        if key not in target:
            raise ValueError(f"Checkpoint key {key!r} is not in the new model")
        if key == "classifier.3.weight":
            if value.ndim != 2 or value.shape[0] != len(old_masks):
                raise ValueError(
                    f"Unexpected classifier weight shape {tuple(value.shape)} "
                    f"for {len(old_masks)} old classes"
                )
            expanded = torch.zeros_like(target[key])
            for new_position, mask in enumerate(new_masks):
                old_position = old_index.get(mask)
                if old_position is not None:
                    expanded[new_position] = value[old_position]
            new_state[key] = expanded
        elif key == "classifier.3.bias":
            if value.ndim != 1 or value.shape[0] != len(old_masks):
                raise ValueError(
                    f"Unexpected classifier bias shape {tuple(value.shape)} "
                    f"for {len(old_masks)} old classes"
                )
            expanded = torch.zeros_like(target[key])
            for new_position, mask in enumerate(new_masks):
                old_position = old_index.get(mask)
                if old_position is not None:
                    expanded[new_position] = value[old_position]
            new_state[key] = expanded
        else:
            if tuple(value.shape) != tuple(target[key].shape):
                raise ValueError(
                    f"Architecture mismatch for {key}: checkpoint "
                    f"{tuple(value.shape)} vs new model {tuple(target[key].shape)}"
                )
            new_state[key] = value
    missing = set(target) - set(new_state)
    if missing:
        raise ValueError(f"Checkpoint is missing weights: {sorted(missing)}")
    model.load_state_dict(new_state)
    added = [mask for mask in new_masks if mask not in old_index]
    removed = [mask for mask in old_masks if mask not in set(new_masks)]
    return {"added_masks": added, "removed_masks": removed}


def build_checkpoint(model, class_masks, training: dict, metrics: dict,
                     split: dict) -> dict:
    return {
        "format": "supervised_behavior_cloning_v1",
        "model_state": model.state_dict(),
        "class_masks": [int(mask) for mask in class_masks],
        "class_labels": [common.mask_label(mask) for mask in class_masks],
        "observation_shape": list(common.OBSERVATION_SHAPE),
        "frame_size": list(common.FRAME_SIZE),
        "decision_frames": int(common.DECISION_FRAMES),
        "fps": float(common.FPS),
        "normalization": "uint8_div_255",
        "button_bits": dict(common.KEY_BITS),
        "driving_buttons": list(common.DRIVING_BUTTONS),
        "training": training,
        "metrics": metrics,
        "split": split,
    }


def save_checkpoint(path: str | Path, payload: dict) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    torch.save(payload, temporary)
    temporary.replace(path)
    return path


def load_checkpoint(path: str | Path, device="cpu"):
    path = Path(path)
    payload = torch.load(path, map_location=device)
    if payload.get("format") != "supervised_behavior_cloning_v1":
        raise ValueError(
            f"{path} is not a supervised behavior-cloning checkpoint. "
            "PPO/DQN teacher checkpoints use a different action table."
        )
    class_masks = [int(mask) for mask in payload["class_masks"]]
    training = payload.get("training", {})
    model = BehaviorCloningCNN(
        n_classes=len(class_masks),
        input_shape=tuple(payload.get("observation_shape",
                                     common.OBSERVATION_SHAPE)),
        features_dim=int(training.get("features_dim", 512)),
        dropout=float(training.get("dropout", 0.05)),
    )
    model.load_state_dict(payload["model_state"])
    model.to(device)
    model.eval()
    return model, class_masks, payload
