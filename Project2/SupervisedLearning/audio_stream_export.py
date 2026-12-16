"""Export a time-ordered single-frame action stream from recorded NPZ runs.

Used for offline audio-policy A/B before the live mGBA test. The model sees
only frames[i]; the exported decisions also carry the human player_mask so the
audio evaluator can score real A->left/right turn events.

Examples (from the project root):
    python SupervisedLearning/audio_stream_export.py `
      --checkpoint SupervisedLearning/checkpoints/bc_model_v8.pt `
      --runs run_09 run_10 --output-dir SupervisedLearning/audio_eval/current
    python SupervisedLearning/audio_stream_export.py `
      --checkpoint SupervisedLearning/future_action/checkpoints/future_action_k63.pt `
      --runs run_09 run_10 --output-dir SupervisedLearning/audio_eval/ahead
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

from src import common, model  # noqa: E402
from src import future_action as fa  # noqa: E402

LEVEL = 1 << common.KEY_BITS["a"]
LEFT = LEVEL | (1 << common.KEY_BITS["left"])
RIGHT = LEVEL | (1 << common.KEY_BITS["right"])


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--data-dir", default=str(common.DEMONSTRATION_DIR))
    parser.add_argument("--runs", nargs="+", default=["run_09", "run_10"])
    parser.add_argument("--output-dir", required=True)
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


def speech_text(mask: int, ahead: bool) -> str | None:
    if ahead:
        if mask == LEFT:
            return "Turn left ahead"
        if mask == RIGHT:
            return "Turn right ahead"
        return None
    return {
        LEVEL: "Accelerate",
        LEFT: "Turn left",
        RIGHT: "Turn right",
    }.get(mask)


def predict_frames(network, frames: np.ndarray, class_masks: list[int],
                   device, batch_size: int) -> list[tuple[int, int]]:
    results = []
    network.eval()
    with torch.inference_mode():
        for start in range(0, len(frames), batch_size):
            batch = frames[start:start + batch_size]
            tensor = torch.from_numpy(
                np.ascontiguousarray(batch)
            ).to(device=device, dtype=torch.float32).div_(255.0).unsqueeze_(1)
            indices = network(tensor).argmax(dim=1).cpu().numpy()
            for index in indices:
                index = int(index)
                results.append((index, int(class_masks[index])))
    return results


def main() -> int:
    args = build_parser().parse_args()
    device = resolve_device(args.device)
    checkpoint = Path(args.checkpoint).resolve()
    network, class_masks, payload = model.load_checkpoint(checkpoint, device)
    class_masks = [int(mask) for mask in class_masks]
    task = payload.get("task")
    ahead = task == "future_action"
    k = int(payload.get("horizon_frames", payload.get("horizon", 0)) or 0)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    events_path = output_dir / "events.jsonl"
    control_path = output_dir / "control_steps.jsonl"
    summary_path = output_dir / "summary.json"

    runs = {}
    data_dir = Path(args.data_dir)
    for run_id in args.runs:
        runs[run_id] = fa.load_run_data(data_dir / f"{run_id}.npz")

    counters = {mask: 0 for mask in class_masks}
    decision_count = 0
    base_time = 1_700_000_000.0
    run_summaries = []
    with events_path.open("w", encoding="utf-8") as events, \
            control_path.open("w", encoding="utf-8") as controls:
        for run_id in args.runs:
            run = runs[run_id]
            predictions = predict_frames(
                network, run.frames, class_masks, device, args.batch_size
            )
            first_frame = int(run.frame_numbers[0])
            run_start_time = base_time
            for i, (index, predicted_mask) in enumerate(predictions):
                wall_time = run_start_time + (
                    int(run.frame_numbers[i]) - first_frame
                ) / common.FPS
                player_mask = int(run.masks[i])
                text = speech_text(predicted_mask, ahead)
                decision_count += 1
                counters[predicted_mask] = counters.get(predicted_mask, 0) + 1
                row = {
                    "type": "decision",
                    "decision": decision_count,
                    "wall_time": wall_time,
                    "frame": int(run.frame_numbers[i]),
                    "predicted_class_index": index,
                    "predicted_mask": predicted_mask,
                    "predicted_label": common.mask_label(predicted_mask),
                    "player_mask": player_mask,
                    "player_label": common.mask_label(player_mask),
                    "speech_text": text,
                    "speech_requested": False,
                    "model_role": "ahead" if ahead else "current",
                    "source_frame": int(run.frame_numbers[i]),
                    "target_frame": (
                        int(run.frame_numbers[i]) + k if ahead else None
                    ),
                }
                events.write(json.dumps(row, ensure_ascii=False) + "\n")
                controls.write(json.dumps({
                    "type": "control_step",
                    "wall_time": wall_time,
                    "predicted_mask": predicted_mask,
                }, ensure_ascii=False) + "\n")
            run_summaries.append({
                "run_id": run_id,
                "samples": int(len(run.masks)),
                "first_frame": first_frame,
                "last_frame": int(run.frame_numbers[-1]),
                "wall_start": run_start_time,
            })
            base_time = run_start_time + (
                int(run.frame_numbers[-1]) - first_frame
            ) / common.FPS + 1.0

    summary = {
        "checkpoint": str(checkpoint),
        "checkpoint_sha256": fa.sha256_file(checkpoint),
        "task": task,
        "model_role": "ahead" if ahead else "current",
        "horizon_frames": k if ahead else None,
        "horizon_seconds": (k / common.FPS) if ahead else None,
        "class_masks": class_masks,
        "class_labels": [common.mask_label(mask) for mask in class_masks],
        "runs": run_summaries,
        "decisions": decision_count,
        "predicted_counts": {
            common.mask_label(mask): count for mask, count in counters.items()
        },
        "events": str(events_path.resolve()),
        "control_steps": str(control_path.resolve()),
        "note": "Model sees only the current frame; labels/player_mask are for scoring.",
    }
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"model_role={summary['model_role']} k={summary['horizon_frames']} "
          f"decisions={decision_count}")
    print(f"events={events_path}")
    print(f"control_steps={control_path}")
    print(f"summary={summary_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
