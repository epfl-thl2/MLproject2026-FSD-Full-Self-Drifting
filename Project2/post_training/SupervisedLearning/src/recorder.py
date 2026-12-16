"""Record manual driving as (current grayscale frame, next key mask) samples."""

from __future__ import annotations

import argparse
import time
from datetime import datetime
from pathlib import Path

import numpy as np

from . import common


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Record a manual Mario Kart run for supervised behavior cloning."
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Output .npz path. Default: demonstrations/run_<timestamp>.npz",
    )
    parser.add_argument("--run-id", default=None,
                        help="Stable id used by the run-based train/val/test split")
    parser.add_argument("--seconds", type=float, default=180.0,
                        help="Maximum recording duration")
    parser.add_argument("--state", default=None,
                        help="mGBA start state to load before recording")
    parser.add_argument("--port", type=int, default=common.PORT)
    parser.add_argument("--no-wait", action="store_true",
                        help="Start immediately instead of waiting for Enter")
    parser.add_argument("--no-reset", action="store_true",
                        help="Do not load the start state; record from the current frame")
    parser.add_argument("--progress-every", type=int, default=25,
                        help="Print a progress line every N decisions")
    return parser


def _print_controls() -> None:
    print("Teacher controls (GBA names map to your keyboard):", flush=True)
    print("  X                          = A / accelerate", flush=True)
    print("  X + Left/Right             = A + Left/Right", flush=True)
    print("  Left/Right alone           = steer without throttle", flush=True)
    print("  Z                          = B / brake", flush=True)
    print("  S + X + Left/Right         = R + A + direction / drift", flush=True)
    print("  Down + Z                   = reverse", flush=True)
    print("  release everything         = coast / recenter", flush=True)
    print("  Q                          = stop and save", flush=True)
    print(f"Decision interval: {common.DECISION_FRAMES} emulator frames "
          f"(~{common.FPS / common.DECISION_FRAMES:.1f} Hz)", flush=True)


def record(args) -> int:
    if args.seconds <= 0:
        print("--seconds must be positive", flush=True)
        return 1
    state_path = common.resolve_state_path(args.state)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_id = args.run_id or f"run_{stamp}"
    output = (
        Path(args.output)
        if args.output
        else common.DEMONSTRATION_DIR / f"{run_id}.npz"
    )
    output.parent.mkdir(parents=True, exist_ok=True)

    reader = common.open_bridge(state_path=state_path, port=args.port)
    frames: list[np.ndarray] = []
    masks: list[int] = []
    frame_numbers: list[int] = []
    frame_ends: list[int] = []
    timestamps: list[float] = []
    skipped_ambiguous = 0
    before_rows: dict[str, list] = {
        name: [] for name in common.TELEMETRY_FIELDS
    }
    after_rows: dict[str, list] = {
        name: [] for name in common.TELEMETRY_FIELDS
    }
    try:
        _print_controls()
        if not args.no_wait:
            input("Press Enter here, then keep the mGBA window focused: ")
        common.automatic.focus_mgba()
        # Load after the prompt so a saved mid-race recovery state does not
        # drift while the terminal has focus.
        if not args.no_reset:
            state = common.load_start_state(reader)
            print(f"Loaded start state: {state_path}", flush=True)
        else:
            state = reader.read()
            print("Recording from the current game frame (no state load).", flush=True)
        print("Recording. Press Q to stop.", flush=True)
        start = time.monotonic()
        deadline = start + args.seconds
        while time.monotonic() < deadline:
            if common._key_down("q"):
                print("Q pressed; stopping.", flush=True)
                break
            # The frame the teacher has just seen is the observation.
            observation = common.capture_observation(reader)
            # Read the teacher's next action, then execute it for exactly the
            # same number of frames the model will use at deployment.
            mask = common.read_driving_mask()
            # Reuse this snapshot as both the diagnostic "before" state and
            # the start frame for the fixed-frame input.  Reading it twice
            # added a full frame callback to every decision.
            before = reader.read()
            frame_start, after = reader.step_keys(
                mask, common.DECISION_FRAMES, start_frame=before.get("frame")
            )
            if common.is_ambiguous_mask(mask):
                skipped_ambiguous += 1
                continue
            frames.append(observation)
            masks.append(int(mask))
            frame_numbers.append(int(frame_start))
            frame_ends.append(int(after.get("frame", frame_start)))
            timestamps.append(time.monotonic() - start)
            for name in common.TELEMETRY_FIELDS:
                before_rows[name].append(before.get(name))
                after_rows[name].append(after.get(name))
            if args.progress_every and len(masks) % args.progress_every == 0:
                elapsed = max(1e-9, time.monotonic() - start)
                print(
                    f"samples={len(masks)} "
                    f"rate={len(masks) / elapsed:.1f} sample/s "
                    f"mask={common.mask_label(mask)} "
                    f"speed={after.get('speed')} lap={after.get('lap')} "
                    f"cp={after.get('cp')}",
                    flush=True,
                )
    except KeyboardInterrupt:
        print("\nRecording interrupted.", flush=True)
    except (OSError, RuntimeError, TimeoutError, ValueError) as error:
        print(f"\nRecording stopped by error: {error}", flush=True)
    finally:
        reader.close()

    if not frames:
        print("No samples were recorded; nothing saved.", flush=True)
        return 1

    payload = {
        "frames": np.stack(frames).astype(np.uint8),
        "masks": np.asarray(masks, dtype=np.int64),
        "frame_numbers": np.asarray(frame_numbers, dtype=np.int64),
        "frame_ends": np.asarray(frame_ends, dtype=np.int64),
        "timestamps": np.asarray(timestamps, dtype=np.float64),
        "run_id": np.asarray(run_id),
        "decision_frames": np.asarray(common.DECISION_FRAMES, dtype=np.int64),
        "fps": np.asarray(common.FPS, dtype=np.float64),
        "created_at": np.asarray(datetime.now().isoformat()),
        "button_bits": np.asarray(str(common.KEY_BITS)),
        "skipped_ambiguous": np.asarray(skipped_ambiguous, dtype=np.int64),
    }
    for name in common.TELEMETRY_FIELDS:
        payload[name] = np.asarray(before_rows[name])
        payload[f"{name}_after"] = np.asarray(after_rows[name])
    # Common short names used by dataset summaries.
    payload["speeds"] = np.asarray(after_rows["speed"])
    payload["laps"] = np.asarray(after_rows["lap"])
    payload["cps"] = np.asarray(after_rows["cp"])
    payload["times"] = np.asarray(after_rows["time"])
    payload["race_states"] = np.asarray(after_rows["race_state"])

    temporary = output.with_name(output.name + ".tmp")
    # np.savez_compressed appends ".npz" when given a path without that
    # suffix, so pass a file handle to keep the temporary name predictable.
    with temporary.open("wb") as handle:
        np.savez_compressed(handle, **payload)
    temporary.replace(output)

    print(f"Saved {len(masks)} samples to {output}", flush=True)
    print(f"Label counts: {common.format_masks(masks)}", flush=True)
    if skipped_ambiguous:
        print(f"Skipped {skipped_ambiguous} contradictory key mask(s).",
              flush=True)
    return 0


def main() -> int:
    return record(build_parser().parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
