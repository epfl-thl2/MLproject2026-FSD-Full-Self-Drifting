"""P0 unit checks for the corrected read-only V8 entry."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import torch

SUPERVISED_DIR = Path(__file__).resolve().parent
AUDIO_REPO = Path(r"E:\exchange-epfl\Machine_Learning\Project2\external\audio-output-test")
for path in (SUPERVISED_DIR, AUDIO_REPO):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from src import common, model  # noqa: E402
import in_game_audio_demo as demo  # noqa: E402
import observation  # noqa: E402


def main() -> int:
    checks = {}
    checks["left_right"] = {
        "33": demo.mask_to_speech(33),
        "17": demo.mask_to_speech(17),
        "1": demo.mask_to_speech(1),
    }
    rgb = np.zeros((160, 240, 3), dtype=np.uint8)
    gray = observation.rgb_to_gray(rgb)
    old = observation.resize_nearest(gray, (160, 240))
    checks["shapes"] = {
        "rgb": list(rgb.shape),
        "gray": list(gray.shape),
        "old_buggy": list(old.shape),
        "gray_ok": tuple(gray.shape) == tuple(common.OBSERVATION_SHAPE),
        "old_buggy_differs": tuple(old.shape) != tuple(common.OBSERVATION_SHAPE),
    }

    before = {"frame": 100, "generation": 7}
    after = {"frame": 100, "generation": 7}
    checks["capture_reason"] = {
        "valid": demo.capture_reason(rgb, before, after, 0),
        "rgb_missing": demo.capture_reason(None, before, after, 0),
        "rgb_wrong": demo.capture_reason(
            np.zeros((240, 160, 3), dtype=np.uint8), before, after, 0
        ),
        "generation": demo.capture_reason(
            rgb, {"frame": 100, "generation": 7},
            {"frame": 100, "generation": 8}, 0
        ),
        "frame_skew": demo.capture_reason(
            rgb, {"frame": 100, "generation": 7},
            {"frame": 101, "generation": 7}, 0
        ),
        "state_missing": demo.capture_reason(
            rgb, {"frame": -1, "generation": 7},
            {"frame": -1, "generation": 7}, 0
        ),
    }

    checkpoint = common.CHECKPOINT_DIR / "bc_model_v8.pt"
    network, class_masks, _ = model.load_checkpoint(checkpoint, torch.device("cpu"))
    wrong_rejected = False
    try:
        demo.predict(network, class_masks, gray.reshape(240, 160))
    except ValueError:
        wrong_rejected = True
    checks["wrong_shape_rejected"] = wrong_rejected

    expected = {
        "left_right": {"33": "Turn left", "17": "Turn right", "1": "Accelerate"},
        "shapes": {
            "rgb": [160, 240, 3],
            "gray": [160, 240],
            "old_buggy": [240, 160],
            "gray_ok": True,
            "old_buggy_differs": True,
        },
        "capture_reason": {
            "valid": None,
            "rgb_missing": "rgb_missing",
            "rgb_wrong": "rgb_shape_(240, 160, 3)",
            "generation": "generation_changed",
            "frame_skew": "frame_skew_1",
            "state_missing": "state_missing",
        },
        "wrong_shape_rejected": True,
    }
    checks["passed"] = checks == expected
    print(json.dumps(checks, ensure_ascii=False, indent=2))
    return 0 if checks["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
