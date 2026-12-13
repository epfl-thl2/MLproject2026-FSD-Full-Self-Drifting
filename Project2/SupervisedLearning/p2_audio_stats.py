"""Summarize P2 speech scheduling from one in-game demo run."""

from __future__ import annotations

import argparse
import json
import statistics
from collections import Counter
from pathlib import Path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events", required=True)
    parser.add_argument("--speech-events", required=True)
    parser.add_argument("--output", default=None)
    return parser


def load_jsonl(path: Path) -> list[dict]:
    rows = []
    with path.open("r", encoding="utf-8-sig") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def direction(text: str | None) -> str | None:
    if not text:
        return None
    lowered = text.lower()
    if "left" in lowered:
        return "left"
    if "right" in lowered:
        return "right"
    if "straight" in lowered:
        return "straight"
    return None


def player_direction(mask: int) -> str:
    left = bool(mask & (1 << 5))
    right = bool(mask & (1 << 4))
    if left and not right:
        return "left"
    if right and not left:
        return "right"
    return "straight" if mask & 1 else "release"


def main() -> int:
    args = build_parser().parse_args()
    rows = load_jsonl(Path(args.events))
    speech = load_jsonl(Path(args.speech_events))
    decisions = [row for row in rows if row.get("type") == "decision"]
    if not decisions:
        raise ValueError("no decisions")
    duration = float(decisions[-1]["wall_time"]) - float(decisions[0]["wall_time"])
    frame_deltas = [
        int(decisions[i]["frame"]) - int(decisions[i - 1]["frame"])
        for i in range(1, len(decisions))
    ]
    spoken = [row for row in speech if row.get("spoken")]
    speech_times = [float(row["request_wall_time"]) for row in spoken]
    intervals = [b - a for a, b in zip(speech_times, speech_times[1:])]
    latencies = []
    for row in spoken:
        request = float(row["request_wall_time"])
        match = min(
            decisions,
            key=lambda decision: abs(float(decision["wall_time"]) - request),
        )
        if abs(float(match["wall_time"]) - request) < 0.5:
            start = row.get("speech_start_wall_time")
            if start is not None:
                latencies.append(float(start) - float(match["wall_time"]))

    follow_hits = 0
    follow_total = 0
    for row in spoken:
        wanted = direction(row.get("text"))
        if wanted not in ("left", "right"):
            continue
        start = row.get("speech_start_wall_time")
        if start is None:
            continue
        start = float(start)
        follow_total += 1
        window = [
            decision for decision in decisions
            if start <= float(decision["wall_time"]) <= start + 1.0
        ]
        if any(
            player_direction(int(decision.get("player_mask", 0) or 0)) == wanted
            for decision in window
        ):
            follow_hits += 1

    active_decisions = [
        decision for decision in decisions if decision.get("audio_active")
    ]
    idle_decisions = [
        decision for decision in decisions if not decision.get("audio_active")
    ]

    def hz(items):
        if len(items) < 2:
            return None
        return (len(items) - 1) / (
            float(items[-1]["wall_time"]) - float(items[0]["wall_time"])
        )

    result = {
        "decisions": len(decisions),
        "duration_seconds": duration,
        "inference_hz": len(decisions) / duration if duration > 0 else None,
        "frame_deltas": {str(key): value for key, value in sorted(Counter(frame_deltas).items())},
        "capture_mismatches": sum(
            row.get("type") == "capture_mismatch" for row in rows
        ),
        "pd_fresh": sum(bool(row.get("pd_fresh")) for row in decisions),
        "pd_usable": sum(bool(row.get("pd_usable")) for row in decisions),
        "pd_reset": sum(bool(row.get("pd_reset")) for row in decisions),
        "scheduler_reasons": dict(Counter(
            row.get("scheduler_reason") for row in decisions
        )),
        "v8_directions": dict(Counter(row.get("v8_direction") for row in decisions)),
        "pd_directions": dict(Counter(row.get("pd_direction") for row in decisions)),
        "spoken_requests": len(spoken),
        "speech_texts": dict(Counter(row.get("text") for row in spoken)),
        "speech_intervals": {
            "median": statistics.median(intervals) if intervals else None,
            "min": min(intervals) if intervals else None,
            "under_1s": sum(value < 1.0 for value in intervals),
            "count": len(intervals),
        },
        "speech_outcomes": dict(Counter(str(row.get("outcome")) for row in speech)),
        "speech_durations": [
            row.get("duration") for row in spoken if row.get("duration") is not None
        ],
        "candidate_to_speech": {
            "median": statistics.median(latencies) if latencies else None,
            "p95": (
                statistics.quantiles(latencies, n=20)[-1]
                if len(latencies) >= 20 else (max(latencies) if latencies else None)
            ),
            "count": len(latencies),
        },
        "follow_rate": {
            "hits": follow_hits,
            "denominator": follow_total,
            "rate": follow_hits / follow_total if follow_total else None,
        },
        "vision_during_speech": {
            "active_decisions": len(active_decisions),
            "active_hz": hz(active_decisions),
            "idle_hz": hz(idle_decisions),
        },
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.output:
        path = Path(args.output)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
