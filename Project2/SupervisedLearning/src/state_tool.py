"""Save the current mGBA state for a targeted recovery demonstration.

Workflow:
    1. Drive manually until the mistake you want the model to recover from.
    2. Run this script and load the generated Lua bridge in mGBA.
    3. Unpause mGBA if it is paused; the current state is saved.
    4. Record the recovery with:
       python record.py --state <saved.state> --run-id correction_01

The saved state is a normal mGBA state file, so ``record.py --state`` can load
it and the teacher can demonstrate only the correction.
"""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

from . import common


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Save the current mGBA state at a mistake location."
    )
    parser.add_argument(
        "--output",
        default=str(common.CHECKPOINT_DIR / "recovery_states" / "state.state"),
        help="State file to write",
    )
    parser.add_argument("--port", type=int, default=common.PORT)
    parser.add_argument("--timeout", type=float, default=60.0,
                        help="Seconds to wait for mGBA to start running again")
    return parser


def save_state(args) -> int:
    output = Path(args.output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    reader = common.open_bridge(state_path=output, port=args.port)
    try:
        reader.timeout = max(reader.timeout, float(args.timeout))
        print(
            "If mGBA is paused, unpause it now. The state is saved on the "
            "next emulator frame.",
            flush=True,
        )
        # Arm SAVE first: if mGBA was paused, it runs on the first frame after
        # the user unpauses, before the kart can drift away from the mistake.
        reader.save_state()
        state = reader.read()
        metadata = common.telemetry_snapshot(state)
        metadata.update({
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "state_path": str(output),
        })
        common.write_json(output.with_suffix(".json"), metadata)
        print(f"Saved state: {output}", flush=True)
        print(f"Telemetry: {metadata}", flush=True)
        try:
            reader.finish()
        except (OSError, RuntimeError, ValueError) as error:
            # SAVE and the metadata write succeeded before the final handshake.
            print(f"State and metadata saved, but session cleanup failed: {error}",
                  flush=True)
        else:
            print("Save complete.", flush=True)
        print(
            "Next: python record.py --state "
            f'"{output}" --run-id correction_01 --seconds 20',
            flush=True,
        )
    finally:
        reader.close()
    return 0


def main() -> int:
    return save_state(build_parser().parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
