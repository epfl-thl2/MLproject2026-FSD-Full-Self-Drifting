#!/usr/bin/env python3
"""Read-only inspection of Mario Kart save states.

For every requested state file this tool loads the state into mGBA through the
existing Lua bridge, records the telemetry that the evaluator would see, and
writes the rendered frame (the same 160x240 grayscale observation the policy
consumes, plus a colour viewport when available).

It never runs a policy, never touches evaluation outputs and never modifies a
save state.
"""

from __future__ import annotations

import argparse
import json
import shutil
import time
from pathlib import Path

import numpy as np

from src import common


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Inspect save states read-only")
    parser.add_argument("states", nargs="+", help="state files to inspect")
    parser.add_argument("--out", required=True, help="output directory")
    parser.add_argument("--port", type=int, default=common.PORT)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    runtime = common.TMP_DIR / "baseline_runtime.state"
    runtime.parent.mkdir(parents=True, exist_ok=True)

    reader = None
    rows: list[dict] = []
    try:
        for raw in args.states:
            path = Path(raw).resolve()
            name = f"{path.parent.name}_{path.stem}{path.suffix.replace('.', '_')}"
            shutil.copy2(path, runtime)
            if reader is None:
                reader = common.open_bridge(
                    state_path=runtime, port=args.port, auto_load_lua=True,
                )
            else:
                reader.reconnect()

            reader.load_state()
            time.sleep(0.25)
            state = reader.read()
            gray = common.capture_observation(reader)

            gray_path = out / f"{name}_gray.bmp"
            gray_rgb = np.repeat(gray[:, :, None], 3, axis=2)
            common.observation.save_bmp(gray_path, gray_rgb)

            color_path = out / f"{name}_color.bmp"
            color_error = None
            try:
                color = reader.capture_rgb()
                common.observation.save_bmp(color_path, color)
            except Exception as error:  # pragma: no cover - visual aid only
                color_error = str(error)

            row = {
                "state_path": str(path),
                "name": name,
                "telemetry": common.telemetry_snapshot(state),
                "is_valid_start_state": common.is_valid_start_state(state),
                "gray_observation": str(gray_path),
                "color_observation": str(color_path) if color_error is None else None,
                "color_error": color_error,
                "emulator_frame_at_capture": int(state.get("frame", -1)),
            }
            rows.append(row)
            print(json.dumps(row, indent=2), flush=True)
    finally:
        if reader is not None:
            try:
                reader.close()
            except Exception:
                pass

    (out / "state_audit.json").write_text(
        json.dumps({"states": rows}, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Audit written to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
