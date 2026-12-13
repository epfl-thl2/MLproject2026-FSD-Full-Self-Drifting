"""Smoke-check the trained normal/recover state head."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import torch

SUPERVISED_DIR = Path(__file__).resolve().parent
if str(SUPERVISED_DIR) not in sys.path:
    sys.path.insert(0, str(SUPERVISED_DIR))

from src import common, model, state_head  # noqa: E402


def features_for(v8, frames, device):
    tensor = torch.from_numpy(frames).to(device=device, dtype=torch.float32)
    tensor = tensor.div_(255.0).unsqueeze_(1)
    with torch.no_grad():
        current = v8.features(tensor)
        previous = torch.cat([current[:1], current[:-1]], dim=0)
        return torch.cat([current, previous], dim=1)


def main() -> int:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    v8, _, _ = model.load_checkpoint(
        common.CHECKPOINT_DIR / "bc_model_v8.pt", device=device
    )
    head, payload = state_head.load_state_head(
        common.CHECKPOINT_DIR / "state_head_v2.pt", device=device
    )
    outputs = {}
    ranges = {"recovery_07": (16, 32), "run_11": (128, 144)}
    for name in ("recovery_07", "run_11"):
        start, end = ranges[name]
        with np.load(common.DEMONSTRATION_DIR / f"{name}.npz",
                    allow_pickle=False) as data:
            frames = np.asarray(data["frames"][start:end], dtype=np.uint8)
        with torch.no_grad():
            probs = torch.softmax(head(features_for(v8, frames, device)), dim=1)
            values = probs[:, 1].cpu().numpy()
        outputs[name] = {
            "mean_recover_probability": float(values.mean()),
            "above_threshold": int((values >= payload["threshold"]).sum()),
            "samples": int(len(values)),
        }
    report = {
        "threshold": float(payload["threshold"]),
        "v8_sha256": payload["v8_sha256"],
        "outputs": outputs,
        "passed": (
            outputs["recovery_07"]["mean_recover_probability"]
            > outputs["run_11"]["mean_recover_probability"]
            and outputs["recovery_07"]["above_threshold"] > 0
        ),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
