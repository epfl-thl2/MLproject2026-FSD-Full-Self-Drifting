import json
import sys
from pathlib import Path

sys.path.insert(0, "/Users/anthony/Projects/University/Mario-EPFL/audio-output-aggregation-worktree")

from decision_aggregation import (
    AggregationConfig,
    DecisionAggregator,
    LEFT,
    RIGHT,
    UNCERTAIN,
    load_log,
)

ROOT = Path("/Users/anthony/Projects/University/Mario-EPFL/audio-output-aggregation-worktree")
DURATIONS = json.loads((ROOT / "audio_v3_experiment/duration_measurements.json").read_text())
BASE = Path("/Users/anthony/Projects/University/Mario-EPFL/MLproject2026-FSD-Full-Self-Drifting/Project2/SupervisedLearning/stage8/b4_evaluation")

NORMAL = [
    BASE / "normal/candidate/b4_normal_candidate_r3_normal_standing_grid_a1/events.jsonl",
    BASE / "normal/candidate/b4_normal_candidate_r4_normal_standing_grid_a1/events.jsonl",
    BASE / "normal/candidate/b4_normal_candidate_r5_normal_standing_grid_a1/events.jsonl",
]
RECOVERY = [
    BASE / "recovery/candidate/b4_recovery_candidate_tune_left_a_24_f3600_repeat_01/events.jsonl",
    BASE / "recovery/candidate/b4_recovery_candidate_tune_right_a_24_f6600_repeat_01/events.jsonl",
]
CONFIG = AggregationConfig(
    window_seconds=0.50,
    dominance_threshold=0.60,
    continuity_threshold=0.22,
    transition_threshold=0.10,
    conflict_ratio=0.50,
)
RATES = (180, 220, 260)


def percentile(values, p):
    if not values:
        return None
    values = sorted(values)
    index = min(len(values) - 1, max(0, round((len(values) - 1) * p)))
    return values[index]


def stats(values):
    return {"p50": percentile(values, 0.5), "p95": percentile(values, 0.95)}


def intent_at(results, timestamp):
    found = UNCERTAIN
    for result in results:
        if result["timestamp"] > timestamp:
            break
        found = result["selected_intent"]
    return found


def overlap_duration(events, start, end, intent):
    total = 0.0
    for event in events:
        if event["intent"] != intent:
            continue
        left = max(start, event["start"])
        right = min(end, event["end"])
        if right > left:
            total += right - left
    return total


def simulate(decisions, results, durations):
    events = []
    active = None
    last_spoken = None
    pending = None
    pending_since = None

    def start_speech(intent, now):
        nonlocal active, last_spoken, pending, pending_since
        duration = durations[intent]
        active = {
            "intent": intent,
            "start": now,
            "end": now + duration,
            "wait": now - (pending_since if pending_since is not None else now),
            "pending_since": pending_since,
        }
        last_spoken = intent
        pending = None
        pending_since = None

    while True:
        if active is not None:
            end_time = active["end"]
            next_decision_time = None
            # Process all intents up to playback end, then re-evaluate at end.
            end_intent = intent_at(results, end_time)
            events.append(active)
            active = None
            if end_intent == UNCERTAIN:
                last_spoken = None
                pending = None
                pending_since = None
            elif end_intent != last_spoken:
                pending = end_intent
                pending_since = end_time
            if pending is not None:
                start_speech(pending, end_time)
            continue

        if not decisions:
            break
        decision = decisions[0]
        result = results[0]
        decisions = decisions[1:]
        results = results[1:]
        timestamp = decision["timestamp"]
        intent = result["selected_intent"]
        if intent == UNCERTAIN:
            last_spoken = None
            pending = None
            pending_since = None
            continue
        if intent != pending:
            pending = intent
            pending_since = timestamp
        if pending != last_spoken:
            start_speech(pending, timestamp)

    wall_duration = events[-1]["end"] - results[0]["timestamp"] if events else 0.0
    waits = [event["wait"] for event in events]
    stale_at_end = 0
    changed_during = 0
    for event in events:
        end_intent = intent_at(results, event["end"])
        if end_intent != event["intent"]:
            stale_at_end += 1
        during = [
            result["selected_intent"]
            for result in results
            if event["start"] < result["timestamp"] <= event["end"]
        ]
        if any(intent != event["intent"] for intent in during):
            changed_during += 1

    all_results = results
    # results were consumed above; rebuild for coverage using a fresh reference passed by caller is simpler.
    return {
        "events": events,
        "speech_count": len(events),
        "speech_rate_hz": len(events) / wall_duration if wall_duration > 0 else None,
        "wait_seconds": stats(waits),
        "stale_at_end": stale_at_end,
        "stale_at_end_share": stale_at_end / len(events) if events else None,
        "changed_during_share": changed_during / len(events) if events else None,
        "full_playback_rate": 1.0 if events else None,
        "all_results": all_results,
    }


def simulate_with_results(decisions, results, durations):
    # Same logic as simulate(), preserving a separate copy of results for coverage.
    original_results = list(results)
    all_results = original_results
    events = []
    active = None
    last_spoken = None
    pending = None
    pending_since = None

    def latest_intent(timestamp):
        return intent_at(original_results, timestamp)

    def start_speech(intent, now):
        nonlocal active, last_spoken, pending, pending_since
        duration = durations[intent]
        active = {
            "intent": intent,
            "start": now,
            "end": now + duration,
            "wait": now - (pending_since if pending_since is not None else now),
        }
        last_spoken = intent
        pending = None
        pending_since = None

    index = 0
    while index < len(decisions):
        if active is not None and active["end"] <= decisions[index]["timestamp"]:
            events.append(active)
            end_intent = latest_intent(active["end"])
            active = None
            if end_intent == UNCERTAIN:
                last_spoken = None
                pending = None
                pending_since = None
            elif end_intent != last_spoken:
                pending = end_intent
                pending_since = active_end if False else events[-1]["end"]
            if pending is not None:
                start_speech(pending, events[-1]["end"])
            continue

        decision = decisions[index]
        intent = original_results[index]["selected_intent"]
        timestamp = decision["timestamp"]
        index += 1
        if intent == UNCERTAIN:
            if active is None:
                last_spoken = None
                pending = None
                pending_since = None
            continue
        if intent != pending:
            pending = intent
            pending_since = timestamp
        if active is None and pending != last_spoken:
            start_speech(pending, timestamp)

    if active is not None:
        events.append(active)

    log_start = original_results[0]["timestamp"]
    log_end = original_results[-1]["timestamp"]
    duration = log_end - log_start
    waits = [event["wait"] for event in events]
    stale_at_end = sum(
        1 for event in events if latest_intent(event["end"]) != event["intent"]
    )
    changed_during = 0
    for event in events:
        during = [
            result["selected_intent"]
            for result in original_results
            if event["start"] < result["timestamp"] <= event["end"]
        ]
        if any(value != event["intent"] for value in during):
            changed_during += 1

    actionable_time = 0.0
    actionable_covered = 0.0
    direction_time = 0.0
    direction_covered = 0.0
    for i in range(len(decisions) - 1):
        start = decisions[i]["timestamp"]
        end = decisions[i + 1]["timestamp"]
        intent = original_results[i]["selected_intent"]
        if intent == UNCERTAIN:
            continue
        actionable_time += end - start
        actionable_covered += overlap_duration(events, start, end, intent)
        if intent in (LEFT, RIGHT):
            direction_time += end - start
            direction_covered += overlap_duration(events, start, end, intent)

    return {
        "speech_count": len(events),
        "speech_rate_hz": len(events) / duration if duration > 0 else None,
        "wait_seconds": stats(waits),
        "stale_at_end_share": stale_at_end / len(events) if events else None,
        "changed_during_share": changed_during / len(events) if events else None,
        "full_playback_rate": 1.0 if events else None,
        "coverage_all": actionable_covered / actionable_time if actionable_time else None,
        "coverage_direction": direction_covered / direction_time if direction_time else None,
        "start_consistency": sum(
            1 for event in events
            if latest_intent(event["start"]) == event["intent"]
        ) / len(events) if events else None,
        "end_consistency": sum(
            1 for event in events
            if latest_intent(event["end"]) == event["intent"]
        ) / len(events) if events else None,
    }


def mean(values):
    values = [value for value in values if value is not None]
    return round(sum(values) / len(values), 4) if values else None


def aggregate(rows):
    keys = (
        "speech_rate_hz", "coverage_all", "coverage_direction",
        "stale_at_end_share", "changed_during_share", "start_consistency",
        "end_consistency", "full_playback_rate",
    )
    return {key: mean([row[key] for row in rows]) for key in keys} | {
        "speech_count": mean([row["speech_count"] for row in rows]),
        "wait_p50": mean([row["wait_seconds"]["p50"] for row in rows]),
        "wait_p95": mean([row["wait_seconds"]["p95"] for row in rows]),
    }


def main():
    output = {
        "notice": "SIMULATED RESULTS. No speech was played during capacity evaluation.",
        "fixed_A3": {
            "window_seconds": CONFIG.window_seconds,
            "dominance_threshold": CONFIG.dominance_threshold,
            "continuity_threshold": CONFIG.continuity_threshold,
            "transition_threshold": CONFIG.transition_threshold,
            "conflict_ratio": CONFIG.conflict_ratio,
        },
        "duration_basis": "primary=effective_audio_seconds; sensitivity=raw_audio_seconds",
        "scenarios": {},
    }
    for scenario, paths in (("normal", NORMAL), ("recovery", RECOVERY)):
        decision_sets = []
        result_sets = []
        for path in paths:
            decisions = load_log(path)
            aggregator = DecisionAggregator("A3", CONFIG)
            result_sets.append([aggregator.update(d["mask"], d["timestamp"]) for d in decisions])
            decision_sets.append(decisions)
        output["scenarios"][scenario] = {}
        for set_name in ("three_word", "full_phrase"):
            output["scenarios"][scenario][set_name] = {}
            for rate in RATES:
                for basis, key in (("effective", "effective_audio_seconds"),
                                   ("raw", "raw_audio_seconds")):
                    durations = {
                        intent: DURATIONS["items"][set_name][intent][str(rate)][key]
                        for intent in ("STRAIGHT", "LEFT", "RIGHT")
                    }
                    rows = [
                        simulate_with_results(decisions, results, durations)
                        for decisions, results in zip(decision_sets, result_sets)
                    ]
                    label = f"{rate}_{basis}"
                    output["scenarios"][scenario][set_name][label] = aggregate(rows)
    (ROOT / "audio_v3_experiment/speech_capacity_simulation.json").write_text(
        json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
