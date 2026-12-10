#!/usr/bin/env python3
"""Play & Collect: passive collection followed by automatic data selection."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import collect, common, select


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Play normally in mGBA; passively collect and classify races"
    )
    parser.add_argument("--runtime", default=str(common.DEFAULT_RUNTIME))
    parser.add_argument("--rules", default=str(common.DEFAULT_RULES))
    parser.add_argument("--collection-id", default=None)
    parser.add_argument("--output-root", default=None,
                        help="Override runtime raw_root")
    parser.add_argument("--port", type=int, default=None)
    parser.add_argument("--capture-every", type=int, default=None)
    parser.add_argument("--max-races", type=int, default=0)
    parser.add_argument("--max-seconds", type=float, default=0.0)
    parser.add_argument("--track-override", action="append", default=[],
                        metavar="RACE_ID=TRACK",
                        help="Confirm a race track explicitly; repeatable")
    parser.add_argument("--no-auto-load-lua", dest="auto_load_lua",
                        action="store_false", default=True,
                        help="Manually load the generated Lua script in mGBA")
    parser.add_argument("--reprocess", default=None, metavar="SESSION_DIR",
                        help="Reprocess an existing raw session without mGBA")
    parser.add_argument("--materialize", action="store_true",
                        help="Write NPZ files for the resulting dataset version")
    parser.add_argument("--pool-root", default=None,
                        help="Override runtime pool_root for --materialize")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    runtime = common.load_runtime(args.runtime)
    if args.output_root:
        runtime["raw_root"] = str(common.resolve_path(args.output_root))
    if args.pool_root:
        runtime["pool_root"] = str(common.resolve_path(args.pool_root))
    rules = common.load_rules(args.rules)
    overrides = collect.parse_track_overrides(args.track_override)

    if args.reprocess:
        session_dir = common.resolve_path(args.reprocess)
        collect.write_session_index(session_dir, rules, overrides)
        result = select.process_session(
            session_dir, rules, runtime, track_overrides=overrides
        )
        selection = result["summary"]
    else:
        result = collect.run_collection(args, rules, runtime)
        selection = result["selection"]

    materialized = None
    if args.materialize:
        materialized = select.materialize_pool(
            selection["dataset_version"], runtime=runtime
        )
    payload = {
        "schema": "automation_play_collect_summary_v1",
        "created_at": common.now_iso(),
        "selection": selection,
        "materialized": materialized,
    }
    state_dir = Path(runtime["state_root"])
    common.write_json_atomic(state_dir / "last_play_collect.json", payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
