"""Offline A/B for speech pacing on one in-game audio demo log.

Reads the demo's events.jsonl, replays the predicted action stream through
audio_output's baseline/stateful policies, then applies an optional speech gate
(drop or queue latest) and scores:

- spoken requests per minute and directional requests;
- estimated truncation (next accepted speech starts before the phrase ends);
- true left/right turn events from the human player_mask, and whether a correct
  complete direction word started before the turn;
- directional speech during straight driving with no true turn nearby.

The phrase duration is a measured constant, not a claim about every utterance.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

DEFAULT_AUDIO_REPO = Path(
    r"E:\exchange-epfl\Machine_Learning\Project2\external\audio-output-test"
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio-repo", type=Path, default=DEFAULT_AUDIO_REPO)
    parser.add_argument("--events", required=True,
                        help="path to in_game_audio_demo events.jsonl")
    parser.add_argument("--speech-events", default=None,
                        help="optional speech_events.jsonl; scores the actual run")
    parser.add_argument("--full-seconds", type=float, default=1.70)
    parser.add_argument("--short-seconds", type=float, default=1.50)
    parser.add_argument("--lead-window", type=float, default=2.5,
                        help="seconds before a true turn for a useful cue")
    parser.add_argument("--queue-expiry", type=float, default=0.9,
                        help="drop a queued cue older than this many seconds")
    parser.add_argument("--output", default=None,
                        help="optional JSON output path")
    return parser


def load_rows(path: Path) -> list[dict]:
    rows = []
    with path.open("r", encoding="utf-8-sig") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            if row.get("type") == "decision":
                rows.append(row)
    rows.sort(key=lambda row: float(row["wall_time"]))
    return rows


def true_turn_events(rows: list[dict]) -> list[dict]:
    events = []
    index = 1
    while index < len(rows):
        previous = int(rows[index - 1].get("player_mask", 0))
        current = int(rows[index].get("player_mask", 0))
        if previous == 1 and current in (17, 33):
            direction = "right" if current == 17 else "left"
            end = index + 1
            while end < len(rows) and int(rows[end].get("player_mask", 0)) == current:
                end += 1
            events.append({
                "direction": direction,
                "start_time": float(rows[index]["wall_time"]),
                "end_time": float(rows[end - 1]["wall_time"]),
                "start_frame": int(rows[index].get("frame", -1)),
            })
            index = end
        else:
            index += 1
    return events


def event_direction(event: dict) -> str | None:
    key = event.get("key") or ""
    if "left" in key:
        return "left"
    if "right" in key:
        return "right"
    return None


def schedule(events: list[dict], duration: float, gate: str,
             min_gap: float, expiry: float) -> list[dict]:
    if gate == "raw":
        accepted = []
        for event in events:
            accepted.append({**event, "speech_start": float(event["at"])})
        return accepted

    accepted = []
    busy_until = -1e9
    pending = None
    for event in events:
        at = float(event["at"])
        if pending is not None:
            flush_at = max(busy_until + min_gap, float(pending["at"]))
            if at >= flush_at:
                if flush_at <= float(pending["at"]) + expiry:
                    accepted.append({**pending, "speech_start": flush_at})
                    busy_until = flush_at + duration
                pending = None
        if at < busy_until + min_gap:
            if gate in ("queue", "queue_dir"):
                if (
                    gate == "queue_dir"
                    and event_direction(event) is None
                    and pending is not None
                    and event_direction(pending) is not None
                ):
                    continue
                pending = event
            continue
        accepted.append({**event, "speech_start": at})
        busy_until = at + duration
    if pending is not None:
        flush_at = busy_until + min_gap
        if flush_at <= float(pending["at"]) + expiry:
            accepted.append({**pending, "speech_start": flush_at})
    return accepted


def priority_schedule(events: list[dict], duration: float,
                      straight_hold: float, same_lock: float,
                      non_dir_gap: float, expiry: float) -> list[dict]:
    accepted: list[dict] = []
    busy_until = -1e9
    pending = None
    last_direction = None
    last_direction_time = -1e9
    last_non_direction = -1e9

    def flush(now: float) -> None:
        nonlocal busy_until, pending, last_direction, last_direction_time
        if pending is None:
            return
        start = max(busy_until, float(pending["at"]))
        if start > float(pending["at"]) + expiry:
            pending = None
            return
        direction = event_direction(pending)
        accepted.append({**pending, "speech_start": start})
        busy_until = start + duration
        if direction is not None:
            last_direction = direction
            last_direction_time = start
        pending = None

    for event in events:
        at = float(event["at"])
        if pending is not None and at >= max(busy_until, float(pending["at"])):
            flush(at)
        direction = event_direction(event)
        if direction is None:
            if at < busy_until + straight_hold:
                continue
            if at < last_non_direction + non_dir_gap:
                continue
            accepted.append({**event, "speech_start": at})
            busy_until = at + duration
            last_non_direction = at
        else:
            if at < busy_until:
                pending = event
                continue
            if (
                direction == last_direction
                and at - last_direction_time < same_lock
            ):
                continue
            accepted.append({**event, "speech_start": at})
            busy_until = at + duration
            last_direction = direction
            last_direction_time = at
    if pending is not None:
        flush(busy_until + 0.01)
    return accepted


def truncation_count(spoken: list[dict], duration: float) -> int:
    count = 0
    for first, second in zip(spoken, spoken[1:]):
        if float(second["speech_start"]) < float(first["speech_start"]) + duration:
            count += 1
    return count


def score(rows: list[dict], spoken: list[dict], true_events: list[dict],
          duration: float, lead_window: float, duration_seconds: float) -> dict:
    directional = [
        event for event in spoken if event_direction(event) is not None
    ]
    truncations = truncation_count(spoken, duration)
    intervals = [
        float(b["speech_start"]) - float(a["speech_start"])
        for a, b in zip(spoken, spoken[1:])
    ]

    spoken_starts = [float(event["speech_start"]) for event in spoken]
    next_start = {
        index: (spoken_starts[index + 1] if index + 1 < len(spoken_starts) else None)
        for index in range(len(spoken_starts))
    }

    hits = 0
    wrong_direction = 0
    for truth in true_events:
        window_start = truth["start_time"] - lead_window
        candidates = []
        for index, event in enumerate(spoken):
            start = float(event["speech_start"])
            if event_direction(event) != truth["direction"]:
                continue
            if not (window_start <= start <= truth["start_time"]):
                continue
            if start + duration > truth["start_time"]:
                continue
            follow = next_start.get(index)
            if follow is not None and follow < start + duration:
                continue
            candidates.append(event)
        if candidates:
            hits += 1
        opposite = "left" if truth["direction"] == "right" else "right"
        if any(
            event_direction(event) == opposite
            and window_start <= float(event["speech_start"]) <= truth["start_time"]
            for event in directional
        ):
            wrong_direction += 1

    row_times = [float(row["wall_time"]) for row in rows]
    row_states = [int(row.get("player_mask", 0)) for row in rows]

    def state_at(time_value: float) -> int:
        position = 0
        for index, current in enumerate(row_times):
            if current > time_value:
                break
            position = index
        return row_states[position]

    false_straight = 0
    for event in directional:
        start = float(event["speech_start"])
        if state_at(start) != 1:
            continue
        nearby = any(
            start <= truth["start_time"] <= start + lead_window
            for truth in true_events
        )
        if not nearby:
            false_straight += 1

    return {
        "spoken_requests": len(spoken),
        "directional_requests": len(directional),
        "requests_per_minute": (
            len(spoken) / duration_seconds * 60.0 if duration_seconds > 0 else None
        ),
        "directional_per_minute": (
            len(directional) / duration_seconds * 60.0
            if duration_seconds > 0 else None
        ),
        "estimated_truncations": truncations,
        "estimated_truncation_rate": (
            truncations / max(1, len(spoken) - 1) if spoken else None
        ),
        "median_request_gap": statistics.median(intervals) if intervals else None,
        "min_request_gap": min(intervals) if intervals else None,
        "gaps_under_1_5": sum(value < 1.5 for value in intervals),
        "gap_count": len(intervals),
        "true_turn_events": len(true_events),
        "true_turn_hits_complete_before": hits,
        "true_turn_hit_rate": hits / len(true_events) if true_events else None,
        "wrong_direction_events": wrong_direction,
        "directional_during_straight": false_straight,
        "directional_during_straight_per_minute": (
            false_straight / duration_seconds * 60.0
            if duration_seconds > 0 else None
        ),
    }


def main() -> int:
    args = build_parser().parse_args()
    audio_repo = args.audio_repo.resolve()
    if not (audio_repo / "audio_output.py").is_file():
        raise FileNotFoundError(f"audio_output.py not found under {audio_repo}")
    sys.path.insert(0, str(audio_repo))
    import audio_output as ao  # noqa: PLC0415

    rows = load_rows(Path(args.events))
    if not rows:
        raise ValueError("no decision rows found")
    duration_seconds = float(rows[-1]["wall_time"]) - float(rows[0]["wall_time"])
    steps = []
    for row in rows:
        mask = int(row.get("predicted_mask", 0))
        state = ao.mask_to_state(mask)
        if state is None:
            continue
        steps.append({
            "t": float(row["wall_time"]),
            "mask": mask,
            "state": state,
        })
    true_events = true_turn_events(rows)
    if not true_events:
        raise ValueError("no human A->left/right turn events in the log")

    configs = [
        ("baseline_raw", "baseline", 0.0, "full", "raw", 0.0),
        ("baseline_drop_12", "baseline", 0.0, "full", "drop", 1.2),
        ("baseline_queue_12", "baseline", 0.0, "full", "queue", 1.2),
        ("baseline_queue_dir_12", "baseline", 0.0, "full", "queue_dir", 1.2),
        ("baseline_drop_15", "baseline", 0.0, "full", "drop", 1.5),
        ("baseline_queue_15", "baseline", 0.0, "full", "queue", 1.5),
        ("baseline_queue_dir_15", "baseline", 0.0, "full", "queue_dir", 1.5),
        ("stateful_d035_full_raw", "stateful", 0.35, "full", "raw", 0.0),
        ("stateful_d050_full_raw", "stateful", 0.50, "full", "raw", 0.0),
        ("stateful_d075_full_raw", "stateful", 0.75, "full", "raw", 0.0),
        ("stateful_d100_full_raw", "stateful", 1.00, "full", "raw", 0.0),
        ("stateful_d075_short_raw", "stateful", 0.75, "short", "raw", 0.0),
        ("stateful_d075_full_drop_12", "stateful", 0.75, "full", "drop", 1.2),
        ("stateful_d075_full_queue_12", "stateful", 0.75, "full", "queue", 1.2),
        ("stateful_d075_short_drop_12", "stateful", 0.75, "short", "drop", 1.2),
        ("stateful_d075_short_queue_12", "stateful", 0.75, "short", "queue", 1.2),
        ("stateful_d100_short_queue_12", "stateful", 1.00, "short", "queue", 1.2),
        ("stateful_d100_short_drop_15", "stateful", 1.00, "short", "drop", 1.5),
    ]

    results = []
    for name, policy, debounce, vocabulary, gate, min_gap in configs:
        _, events = ao._offline_run(steps, policy, debounce, vocabulary)
        duration = (
            args.short_seconds if vocabulary == "short" else args.full_seconds
        )
        spoken = schedule(events, duration, gate, min_gap, args.queue_expiry)
        metrics = score(
            rows, spoken, true_events, duration,
            args.lead_window, duration_seconds,
        )
        results.append({
            "name": name,
            "policy": policy,
            "debounce": debounce,
            "vocabulary": vocabulary,
            "gate": gate,
            "min_gap": min_gap,
            "phrase_seconds": duration,
            "events_before_gate": len(events),
            "metrics": metrics,
        })

    if args.speech_events:
        speech_rows = []
        with Path(args.speech_events).open("r", encoding="utf-8-sig") as handle:
            for line in handle:
                line = line.strip()
                if line:
                    speech_rows.append(json.loads(line))
        actual = []
        for row in speech_rows:
            if not row.get("spoken"):
                continue
            text = str(row.get("text", ""))
            direction = event_direction({"key": text.lower()})
            key = (
                f"turn_{direction}" if direction is not None
                else "accelerate"
            )
            actual.append({
                "key": key,
                "text": text,
                "at": float(row["request_wall_time"]),
                "speech_start": float(row["request_wall_time"]),
            })
        actual_metrics = score(
            rows, actual, true_events, args.full_seconds,
            args.lead_window, duration_seconds,
        )
        results.append({
            "name": "actual_run",
            "policy": "actual",
            "debounce": None,
            "vocabulary": "actual",
            "gate": "actual",
            "min_gap": None,
            "phrase_seconds": args.full_seconds,
            "events_before_gate": len(actual),
            "metrics": actual_metrics,
        })

    priority_variants = [
        ("priority_hold05_lock10_gap10", 0.5, 1.0, 1.0),
        ("priority_hold05_lock15_gap10", 0.5, 1.5, 1.0),
        ("priority_hold08_lock15_gap12", 0.8, 1.5, 1.2),
        ("priority_hold08_lock20_gap15", 0.8, 2.0, 1.5),
        ("priority_hold05_lock20_gap12", 0.5, 2.0, 1.2),
    ]
    for name, straight_hold, same_lock, non_dir_gap in priority_variants:
        _, events = ao._offline_run(steps, "baseline", 0.0, "full")
        duration = args.full_seconds
        spoken = priority_schedule(
            events, duration, straight_hold, same_lock,
            non_dir_gap, args.queue_expiry,
        )
        metrics = score(
            rows, spoken, true_events, duration,
            args.lead_window, duration_seconds,
        )
        results.append({
            "name": name,
            "policy": "baseline",
            "debounce": 0.0,
            "vocabulary": "full",
            "gate": "priority",
            "min_gap": non_dir_gap,
            "phrase_seconds": duration,
            "events_before_gate": len(events),
            "priority": {
                "straight_hold": straight_hold,
                "same_lock": same_lock,
                "non_dir_gap": non_dir_gap,
            },
            "metrics": metrics,
        })

    results.sort(key=lambda row: (
        -(row["metrics"]["true_turn_hits_complete_before"] or 0),
        row["metrics"]["directional_per_minute"] or 0,
    ))
    payload = {
        "events": str(Path(args.events).resolve()),
        "duration_seconds": duration_seconds,
        "true_turn_events": len(true_events),
        "lead_window_seconds": args.lead_window,
        "full_phrase_seconds": args.full_seconds,
        "short_phrase_seconds": args.short_seconds,
        "results": results,
    }
    print(
        f"log={args.events} duration={duration_seconds:.2f}s "
        f"true_turns={len(true_events)}"
    )
    header = (
        f"{'config':32s} {'spoke':>6s} {'dir':>5s} {'dir/min':>8s} "
        f"{'trunc':>6s} {'gap_med':>8s} {'<1.5':>7s} "
        f"{'hits':>7s} {'straight_fp':>12s}"
    )
    print(header)
    for row in results:
        m = row["metrics"]
        print(
            f"{row['name']:32s} {m['spoken_requests']:6d} "
            f"{m['directional_requests']:5d} "
            f"{m['directional_per_minute'] or 0:8.1f} "
            f"{m['estimated_truncations']:6d} "
            f"{(m['median_request_gap'] or 0):8.3f} "
            f"{m['gaps_under_1_5']:3d}/{m['gap_count']:<3d} "
            f"{m['true_turn_hits_complete_before']:3d}/{m['true_turn_events']:<3d} "
            f"{m['directional_during_straight']:5d} "
            f"({m['directional_during_straight_per_minute'] or 0:5.1f}/min)"
        )
    if args.output:
        path = Path(args.output)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
