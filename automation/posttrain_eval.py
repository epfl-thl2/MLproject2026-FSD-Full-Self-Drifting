#!/usr/bin/env python3
"""Post-train & Evaluate unified entry point.

Runs the full Champion -> Candidate -> Evaluation lifecycle through the
resumable pipeline. Promotion remains an explicit human action.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import common, pipeline, train


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Train and evaluate a Candidate from the current Champion"
    )
    parser.add_argument("--runtime", default=str(common.DEFAULT_RUNTIME))
    parser.add_argument("--profiles", default=str(train.PROFILES_PATH))
    parser.add_argument("--action", default="run",
                        choices=[
                            "run", "resume", "resume-evaluation",
                            "status", "promote", "rollback",
                        ])
    parser.add_argument("--profile", default=None)
    parser.add_argument("--parent", default=None)
    parser.add_argument("--model-id", default=None)
    parser.add_argument("--pool-version", default=None)
    parser.add_argument("--track", action="append", default=[],
                        help="Explicit track scope; repeatable")
    parser.add_argument("--replay", action="append", default=[],
                        help="Historical replay NPZ; repeatable")
    parser.add_argument("--replay-track", action="append", default=[],
                        metavar="NPZ_PATH=TRACK",
                        help="Declare the track of an unlabeled replay NPZ; repeatable")
    parser.add_argument("--no-default-replay", action="store_true",
                        help="Omit the profile's certified historical replay")
    parser.add_argument("--repeat-source", action="append", default=[],
                        metavar="NPZ_PATH=COUNT",
                        help="Explicit repeated sampling after deduplication; repeatable")
    parser.add_argument("--val-data", action="append", default=[],
                        help="Independent validation NPZ; repeatable")
    parser.add_argument("--test-data", action="append", default=[],
                        help="Independent test NPZ; repeatable")
    parser.add_argument("--dry-run", action="store_true",
                        help="Validate inputs and write a plan without training")
    parser.add_argument("--skip-evaluate", action="store_true",
                        help="Skip offline, closed-loop and recommendation")
    parser.add_argument("--skip-offline", action="store_true",
                        help="Skip candidate offline evaluation only")
    parser.add_argument("--skip-closed-loop", action="store_true",
                        help="Skip automatic real-time evaluation only")
    parser.add_argument("--closed-loop-root", action="append", default=[],
                        help="Existing candidate closed-loop run directory; repeatable")
    parser.add_argument("--baseline-root", action="append", default=[],
                        help="Override historical baseline run roots; repeatable")
    parser.add_argument("--run-offline", action="store_true",
                        help="Compatibility flag; offline evaluation is automatic by default")
    parser.add_argument("--confirm", action="store_true",
                        help="Explicit human confirmation for promote/rollback")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    runtime = common.load_runtime(args.runtime)
    if args.action in ("run", "resume", "resume-evaluation", "promote", "rollback"):
        if not args.model_id:
            raise SystemExit("--model-id is required for this action")

    if args.skip_evaluate:
        args.skip_offline = True
        args.skip_closed_loop = True

    if args.action == "run":
        result = pipeline.run(args, runtime)
    elif args.action == "resume":
        result = pipeline.resume(args.model_id, runtime)
    elif args.action == "resume-evaluation":
        result = pipeline.resume_evaluation(args.model_id, runtime)
    elif args.action == "status":
        result = pipeline.status(runtime, args.model_id)
    elif args.action == "promote":
        result = pipeline.promote(args.model_id, runtime, args.confirm)
    else:
        result = pipeline.rollback(args.model_id, runtime, args.confirm)

    state_dir = Path(runtime["state_root"])
    common.write_json_atomic(state_dir / "last_pipeline_result.json", result)
    evaluation = result.get("evaluation")
    if evaluation:
        common.write_json_atomic(state_dir / "last_evaluation.json", evaluation)
    if args.action == "run":
        common.write_json_atomic(state_dir / "last_posttrain_eval.json", result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result.get("status") in ("failed", "blocked"):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
