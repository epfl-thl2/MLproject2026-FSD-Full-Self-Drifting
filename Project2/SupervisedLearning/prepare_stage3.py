#!/usr/bin/env python3
"""Prepare the Stage 3 pilot plan from frozen Stage 1 baseline logs."""

import argparse
from pathlib import Path

from src import stage3


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cases", default="evaluation_cases_stage1_4.json")
    parser.add_argument("--baseline-root", default="log/baseline")
    parser.add_argument("--output", default="stage3")
    parser.add_argument("--state", default="checkpoints/mgba_race8_native.state")
    parser.add_argument("--parent-race-id", default="stage1_race8")
    parser.add_argument("--pilot-size", type=int, default=3)
    args = parser.parse_args()
    payload = stage3.prepare_pilot(
        args.cases, args.baseline_root, args.output, args.state,
        args.parent_race_id, args.pilot_size,
    )
    output = Path(args.output)
    print(f"Pilot manifest: {output / 'pilot_manifest.json'}")
    print(f"Pilot plan: {output / 'pilot_plan.md'}")
    for row in payload["cases"]:
        print(f"  {row['order']}. {row['case_id']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
