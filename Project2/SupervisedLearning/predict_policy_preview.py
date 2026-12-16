"""Compare the frozen V8 controller on current / predicted / real future frames.

Offline (no emulator):
    python predict_policy_preview.py --split test --index 0 \
        --output tmp/policy_preview.bmp

Live (needs mGBA + Lua bridge):
    python predict_policy_preview.py --live --state <state> --repeat 5 \
        --output tmp/policy_preview_live.bmp
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image

from src import common, model, predictor
from src.predict_dataset import FrameFutureDataset, split_future_runs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictor",
                        default=str(common.CHECKPOINT_DIR / "frame_predictor_k64.pt"))
    parser.add_argument("--policy",
                        default=str(common.CHECKPOINT_DIR / "bc_model_v8.pt"))
    parser.add_argument("--data", nargs="*", default=None)
    parser.add_argument("--split", choices=("train", "val", "test"), default="test")
    parser.add_argument("--index", type=int, default=0)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--output", default="tmp/policy_preview.bmp")
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--state", default=None)
    parser.add_argument("--no-reset", action="store_true")
    parser.add_argument("--port", type=int, default=common.PORT)
    parser.add_argument("--repeat", type=int, default=1)
    return parser


def resolve_device(name):
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    device = torch.device(name)
    if device.type == "cuda" and not torch.cuda.is_available():
        return torch.device("cpu")
    return device


def policy_action(network, class_masks, class_labels, image_u8, device):
    tensor = torch.as_tensor(
        np.array(image_u8, dtype=np.uint8, copy=True),
        dtype=torch.float32, device=device,
    ).div_(255.0).unsqueeze_(0).unsqueeze_(0)
    with torch.no_grad():
        probabilities = torch.softmax(network(tensor), dim=1).squeeze(0)
        confidence, index = torch.max(probabilities, dim=0)
    index = int(index.item())
    return class_labels[index], int(class_masks[index]), float(confidence.item())


def to_uint8(tensor) -> np.ndarray:
    return (tensor.squeeze(0) * 255.0).round().clamp(0, 255).byte().numpy()


def save_panel(frames, output: Path, scale: int = 2) -> None:
    canvas = np.concatenate([
        np.repeat(frame[:, :, None], 3, axis=2) for frame in frames
    ], axis=1)
    output.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(canvas).resize(
        (canvas.shape[1] * scale, canvas.shape[0] * scale), Image.NEAREST
    ).save(output)


def load_models(args, device):
    predictor_net, predictor_payload = predictor.load_checkpoint(
        args.predictor, device
    )
    policy_net, class_masks, policy_payload = model.load_checkpoint(
        args.policy, device
    )
    class_labels = policy_payload.get("class_labels") or [
        common.mask_label(mask) for mask in class_masks
    ]
    return (
        predictor_net, predictor_payload,
        policy_net, class_masks, class_labels,
    )


def offline(args, device, predictor_net, predictor_payload,
            policy_net, class_masks, class_labels) -> int:
    horizon = int(predictor_payload.get("horizon", predictor.HORIZON))
    runs, _ = split_future_runs(args.data, val_runs=2, test_runs=2)
    dataset = FrameFutureDataset(runs[args.split], horizon,
                                 tolerance=2, stride=1)
    index = args.index % len(dataset)
    image_t, image_target = dataset[index]
    image_t_u8 = to_uint8(image_t)
    image_target_u8 = to_uint8(image_target)
    predicted_u8 = predictor.predict_1s(
        predictor_net, image_t_u8, 0, device
    )

    current = policy_action(
        policy_net, class_masks, class_labels, image_t_u8, device
    )
    predicted = policy_action(
        policy_net, class_masks, class_labels, predicted_u8, device
    )
    real_future = policy_action(
        policy_net, class_masks, class_labels, image_target_u8, device
    )
    print(f"sample index={index} delta={dataset.samples[index][3]} "
          f"horizon={horizon}")
    print(f"V8(current)       = {current[0]:<10} mask={current[1]:<3} "
          f"p={current[2]:.3f}")
    print(f"V8(predicted)     = {predicted[0]:<10} mask={predicted[1]:<3} "
          f"p={predicted[2]:.3f}")
    print(f"V8(real_future)   = {real_future[0]:<10} mask={real_future[1]:<3} "
          f"p={real_future[2]:.3f}")
    agreement = predicted[0] == real_future[0]
    copy_agreement = current[0] == real_future[0]
    print(f"predicted==real? {agreement}   copy==real? {copy_agreement}")

    save_panel([image_t_u8, predicted_u8, image_target_u8], Path(args.output))
    print(f"saved {args.output} "
          "(left=current, middle=predicted, right=real future)")
    return 0


def live(args, device, predictor_net, policy_net, class_masks,
         class_labels) -> int:
    state_path = common.resolve_state_path(args.state)
    reader = common.open_bridge(state_path=state_path, port=args.port)
    try:
        if not args.no_reset:
            common.load_start_state(reader)
        common.automatic.focus_mgba()
        print("Live preview. Keep mGBA focused; Ctrl+C to stop.", flush=True)
        for iteration in range(1, args.repeat + 1):
            image_t_u8 = common.capture_observation(reader)
            predicted_u8 = predictor.predict_1s(
                predictor_net, image_t_u8, 0, device
            )
            current = policy_action(
                policy_net, class_masks, class_labels, image_t_u8, device
            )
            predicted = policy_action(
                policy_net, class_masks, class_labels, predicted_u8, device
            )
            print(f"[{iteration}/{args.repeat}] "
                  f"V8(current)={current[0]} (p={current[2]:.3f})  "
                  f"V8(predicted)={predicted[0]} (p={predicted[2]:.3f})",
                  flush=True)
            save_panel([image_t_u8, predicted_u8], Path(args.output))
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nStopped.", flush=True)
    finally:
        reader.close()
    print(f"last panel: {args.output}", flush=True)
    return 0


def main() -> int:
    args = build_parser().parse_args()
    device = resolve_device(args.device)
    (predictor_net, predictor_payload,
     policy_net, class_masks, class_labels) = load_models(args, device)
    if args.live:
        return live(args, device, predictor_net, policy_net,
                    class_masks, class_labels)
    return offline(args, device, predictor_net, predictor_payload,
                   policy_net, class_masks, class_labels)


if __name__ == "__main__":
    raise SystemExit(main())
