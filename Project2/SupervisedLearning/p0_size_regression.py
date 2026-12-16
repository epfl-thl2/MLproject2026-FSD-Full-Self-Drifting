"""P0 offline regression for the old (160,240) capture-size bug.

The NPZ frames are native 160x240 grayscale. The old audio entry called
capture_gray(size=(160,240)), which observation.resize_nearest interprets as
(width=160, height=240), yielding 240x160. This script compares V8 predictions
on the native 160x240 frame and that old 240x160 frame.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch

SUPERVISED_DIR = Path(__file__).resolve().parent
if str(SUPERVISED_DIR) not in sys.path:
    sys.path.insert(0, str(SUPERVISED_DIR))

from src import common, dataset, model  # noqa: E402
from src import future_action as fa  # noqa: E402

TARGET_MASKS = {1, 17, 33}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint",
                        default=str(common.CHECKPOINT_DIR / "bc_model_v8.pt"))
    parser.add_argument("--data-dir", default=str(common.DEMONSTRATION_DIR))
    parser.add_argument("--runs", nargs="+", default=["run_09", "run_10"])
    parser.add_argument("--output",
                        default=str(SUPERVISED_DIR / "audio_eval"
                                    / "p0_size_regression.json"))
    parser.add_argument("--device", default="auto")
    parser.add_argument("--batch-size", type=int, default=128)
    return parser


def resolve_device(name: str) -> torch.device:
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    device = torch.device(name)
    if device.type == "cuda" and not torch.cuda.is_available():
        return torch.device("cpu")
    return device


def predict(network, frames: np.ndarray, class_masks: list[int],
            device, batch_size: int) -> np.ndarray:
    predictions = []
    network.eval()
    with torch.inference_mode():
        for start in range(0, len(frames), batch_size):
            batch = frames[start:start + batch_size]
            tensor = torch.from_numpy(
                np.ascontiguousarray(batch)
            ).to(device=device, dtype=torch.float32).div_(255.0).unsqueeze_(1)
            indices = network(tensor).argmax(dim=1).cpu().numpy()
            predictions.extend(
                int(class_masks[int(index)]) for index in indices
            )
    return np.asarray(predictions, dtype=np.int64)


def main() -> int:
    args = build_parser().parse_args()
    device = resolve_device(args.device)
    network, class_masks, payload = model.load_checkpoint(
        args.checkpoint, device
    )
    class_masks = [int(mask) for mask in class_masks]
    if class_masks != [1, 17, 33]:
        raise ValueError(f"Unexpected class masks {class_masks}")

    native_frames = []
    old_frames = []
    human_masks = []
    run_rows = []
    data_dir = Path(args.data_dir)
    for run_id in args.runs:
        run = dataset.load_run(data_dir / f"{run_id}.npz")
        old = np.stack([
            __import__("observation").resize_nearest(frame, (160, 240))
            for frame in run.frames
        ])
        native_frames.append(run.frames)
        old_frames.append(old)
        human_masks.append(np.asarray(run.masks, dtype=np.int64))
        run_rows.append({
            "run_id": run_id,
            "frames": int(len(run.frames)),
            "native_shape": list(run.frames.shape[1:]),
            "old_shape": list(old.shape[1:]),
        })
    native = np.concatenate(native_frames)
    old = np.concatenate(old_frames)
    human = np.concatenate(human_masks)

    native_predictions = predict(
        network, native, class_masks, device, args.batch_size
    )
    old_predictions = predict(
        network, old, class_masks, device, args.batch_size
    )
    valid_human = np.isin(human, list(TARGET_MASKS))
    changed = int(np.sum(native_predictions != old_predictions))
    native_agree = int(np.sum(
        valid_human & (native_predictions == human)
    ))
    old_agree = int(np.sum(
        valid_human & (old_predictions == human)
    ))
    total = int(len(human))
    valid_total = int(valid_human.sum())

    payload = {
        "checkpoint": str(Path(args.checkpoint).resolve()),
        "checkpoint_sha256": fa.sha256_file(args.checkpoint),
        "runs": run_rows,
        "frames": total,
        "valid_human_masks": valid_total,
        "action_changes": changed,
        "action_change_rate": changed / max(1, total),
        "native_human_agreement": native_agree,
        "native_human_agreement_rate": native_agree / max(1, valid_total),
        "old_human_agreement": old_agree,
        "old_human_agreement_rate": old_agree / max(1, valid_total),
        "old_counts": {
            common.mask_label(mask): int(np.sum(old_predictions == mask))
            for mask in class_masks
        },
        "native_counts": {
            common.mask_label(mask): int(np.sum(native_predictions == mask))
            for mask in class_masks
        },
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"frames={total} valid_human={valid_total}")
    print(f"action_changes={changed} ({changed / max(1, total):.4%})")
    print(f"native_agreement={native_agree}/{valid_total} "
          f"({native_agree / max(1, valid_total):.4%})")
    print(f"old_agreement={old_agree}/{valid_total} "
          f"({old_agree / max(1, valid_total):.4%})")
    print(f"output={output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
