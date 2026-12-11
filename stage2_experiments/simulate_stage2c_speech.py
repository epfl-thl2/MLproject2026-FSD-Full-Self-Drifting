"""Stage 2C corrected speech-capacity simulation with three explicit modes.

Run:
    python3 stage2_experiments/simulate_stage2c_speech.py
Self-test:
    python3 stage2_experiments/simulate_stage2c_speech.py --self-test
"""

from __future__ import annotations

import argparse
import bisect
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from decision_aggregation import (  # noqa: E402
    AggregationConfig,
    DecisionAggregator,
    LEFT,
    RIGHT,
    UNCERTAIN,
    load_log,
)

OUT = ROOT / "stage2c_results"
TIMELINE_DIR = OUT / "speech_timelines"
DURATION_DATA = ROOT / "audio_v3_experiment/duration_measurements.json"
BASE = Path("/Users/anthony/Projects/University/Mario-EPFL/MLproject2026-FSD-Full-Self-Drifting/Project2/SupervisedLearning/stage8/b4_evaluation")

LOGS = {
    "normal_r1": BASE / "normal/candidate/b4_normal_candidate_r1_normal_standing_grid_a1/events.jsonl",
    "normal_r2": BASE / "normal/candidate/b4_normal_candidate_r2_normal_standing_grid_a1/events.jsonl",
    "recovery_release": BASE / "recovery/candidate/b4_recovery_candidate_tune_release_18_f1200_repeat_01/events.jsonl",
    "normal_r3": BASE / "normal/candidate/b4_normal_candidate_r3_normal_standing_grid_a1/events.jsonl",
    "normal_r4": BASE / "normal/candidate/b4_normal_candidate_r4_normal_standing_grid_a1/events.jsonl",
    "normal_r5": BASE / "normal/candidate/b4_normal_candidate_r5_normal_standing_grid_a1/events.jsonl",
    "recovery_left": BASE / "recovery/candidate/b4_recovery_candidate_tune_left_a_24_f3600_repeat_01/events.jsonl",
    "recovery_right": BASE / "recovery/candidate/b4_recovery_candidate_tune_right_a_24_f6600_repeat_01/events.jsonl",
}
CONFIG_NAMES = ("A3_d050", "A3_d060")
MODES = ("change_triggered", "change_plus_reminder", "capacity_ceiling")
RATES = (180, 220, 260)
SETS = ("three_word", "full_phrase")
REMINDER_INTERVAL = 2.0
UNKNOWN_INTENTS = (UNCERTAIN,)


def percentile(values, p):
    if not values:
        return None
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, max(0, round((len(ordered) - 1) * p)))]


def stats(values):
    return {"p50": percentile(values, 0.50), "p95": percentile(values, 0.95)}


def make_results(decisions, config):
    aggregator = DecisionAggregator("A3", config)
    return [aggregator.update(item["mask"], item["timestamp"]) for item in decisions]


def simulate(decisions, results, durations, mode, reminder_interval=REMINDER_INTERVAL):
    times = [result["timestamp"] for result in results]

    def latest(timestamp):
        index = bisect.bisect_right(times, timestamp) - 1
        return results[index]["selected_intent"] if index >= 0 else UNCERTAIN

    def reliable(index):
        return results[index]["evidence_status"] == "VALID"

    requests: list[dict] = []
    active = None
    last_announced = None
    pending = None
    pending_since = None
    pending_kind = None

    for index, decision in enumerate(decisions):
        now = decision["timestamp"]
        intent = results[index]["selected_intent"]

        if active is not None and active["end_time"] <= now:
            active["end_of_playback_agreement"] = latest(active["end_time"]) == active["intent"]
            active["start_agreement"] = True
            requests.append(active)
            end_intent = latest(active["end_time"])
            if end_intent != UNCERTAIN and end_intent != last_announced:
                pending = end_intent
                pending_since = active["end_time"]
                pending_kind = "change"
            active = None

        actionable = intent not in UNKNOWN_INTENTS

        if mode == "capacity_ceiling":
            if not actionable:
                last_announced = None
                pending = None
                pending_since = None
            elif intent != last_announced:
                pending = intent
                pending_since = now
                pending_kind = "change"
        else:
            if actionable and intent != last_announced:
                pending = intent
                pending_since = now
                pending_kind = "change"
            elif not actionable:
                pending = None
                pending_since = None
                pending_kind = None

        if active is None and pending is not None:
            duration = durations[pending]
            active = {
                "kind": pending_kind,
                "intent": pending,
                "request_time": pending_since,
                "start_time": now,
                "end_time": now + duration,
                "wait": now - pending_since,
                "duplicate": pending_kind != "reminder" and pending == last_announced,
            }
            last_announced = pending
            pending = None
            pending_since = None
            pending_kind = None

        if (
            mode == "change_plus_reminder"
            and active is None
            and actionable
            and reliable(index)
            and intent == last_announced
            and requests
            and now - requests[-1]["start_time"] >= reminder_interval
        ):
            duration = durations[intent]
            active = {
                "kind": "reminder",
                "intent": intent,
                "request_time": now,
                "start_time": now,
                "end_time": now + duration,
                "wait": 0.0,
                "duplicate": False,
            }
            last_announced = intent
            requests.append(active)
            active = None

    if active is not None:
        active["end_of_playback_agreement"] = latest(active["end_time"]) == active["intent"]
        active["start_agreement"] = True
        requests.append(active)

    duration = results[-1]["timestamp"] - results[0]["timestamp"]
    started = [request for request in requests if "start_time" in request]
    changes = []
    previous = UNCERTAIN
    for result in results:
        intent = result["selected_intent"]
        if intent != UNCERTAIN and intent != previous:
            changes.append((result["timestamp"], intent))
        previous = intent

    def covered(change):
        timestamp, intent = change
        return any(
            request["intent"] == intent
            and request["request_time"] <= timestamp + 0.50
            and request["end_time"] >= timestamp
            for request in requests
        )

    superseded = sum(
        1 for request in requests
        if not request.get("end_of_playback_agreement", True)
    )
    reminders = sum(1 for request in requests if request["kind"] == "reminder")
    duplicates = sum(1 for request in requests if request["duplicate"])
    waits = [request["wait"] for request in requests]
    occupancy = sum(
        request["end_time"] - request["start_time"] for request in requests
    ) / max(duration, 1e-9)

    return {
        "speech_request_frequency_hz": len(requests) / max(duration, 1e-9),
        "actual_playback_frequency_hz": len(started) / max(duration, 1e-9),
        "direction_change_coverage": (
            sum(covered(change) for change in changes) / len(changes) if changes else None
        ),
        "direction_changes": len(changes),
        "reminder_frequency_hz": reminders / max(duration, 1e-9),
        "duplicate_instruction_rate": duplicates / len(requests) if requests else None,
        "superseded_instruction_rate": superseded / len(requests) if requests else None,
        "instruction_waiting_delay": stats(waits),
        "end_of_playback_agreement": (
            sum(1 for request in requests if request.get("end_of_playback_agreement")) / len(requests)
            if requests else None
        ),
        "speech_channel_occupancy": occupancy,
        "requests": requests,
    }


def self_test() -> int:
    durations = {"STRAIGHT": 0.4, LEFT: 0.4, RIGHT: 0.4}
    decisions = [{"mask": mask, "timestamp": index * 0.1} for index, mask in enumerate(
        [1] * 25 + [33] * 10 + [1] * 10 + [17] * 10
    )]
    results = make_results(decisions, AggregationConfig(
        window_seconds=0.5, dominance_threshold=0.5,
        continuity_threshold=0.22, transition_threshold=0.10,
    ))
    change = simulate(decisions, results, durations, "change_triggered", 2.0)
    reminder = simulate(decisions, results, durations, "change_plus_reminder", 0.5)
    capacity = simulate(decisions, results, durations, "capacity_ceiling", 2.0)
    assert reminder["reminder_frequency_hz"] > change["reminder_frequency_hz"] == 0
    assert capacity["speech_request_frequency_hz"] >= change["speech_request_frequency_hz"]
    assert all(request["end_time"] >= request["start_time"] for request in change["requests"])
    print("SPEECH_SIM_SELF_TEST_PASS")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return self_test()

    OUT.mkdir(parents=True, exist_ok=True)
    TIMELINE_DIR.mkdir(parents=True, exist_ok=True)
    duration_data = json.loads(DURATION_DATA.read_text())
    duration_map = {
        set_name: {
            rate: {
                intent: duration_data["items"][set_name][intent][str(rate)]["raw_audio_seconds"]
                for intent in ("STRAIGHT", LEFT, RIGHT)
            }
            for rate in RATES
        }
        for set_name in SETS
    }

    summary = {
        "notice": "SIMULATED RESULTS. Audio files were generated and measured separately; no playback was used in these simulations.",
        "duration_basis": "raw_audio_seconds from existing WAV files",
        "modes": MODES,
        "vocabulary": {
            "three_word": {"STRAIGHT": "Straight", LEFT: "Left", RIGHT: "Right", UNCERTAIN: "Silence"},
            "full_phrase": {"STRAIGHT": "Accelerate", LEFT: "Turn left", RIGHT: "Turn right", UNCERTAIN: "Silence"},
        },
        "reminder_interval_seconds": REMINDER_INTERVAL,
        "results": {},
    }

    decision_cache = {name: load_log(path) for name, path in LOGS.items()}
    result_cache = {}
    for config_name in CONFIG_NAMES:
        dominance = 0.50 if config_name.endswith("050") else 0.60
        config = AggregationConfig(
            dominance_threshold=dominance,
            window_seconds=0.50,
            continuity_threshold=0.22,
            transition_threshold=0.10,
            recency_weight="uniform",
            conflict_ratio=0.50,
            input_timeout_seconds=1.00,
        )
        result_cache[config_name] = {
            name: make_results(decision_cache[name], config) for name in LOGS
        }

    for mode in MODES:
        timeline_path = TIMELINE_DIR / f"{mode}.jsonl"
        with timeline_path.open("w", encoding="utf-8") as handle:
            for config_name in CONFIG_NAMES:
                for set_name in SETS:
                    for rate in RATES:
                        durations = duration_map[set_name][rate]
                        for log_name in LOGS:
                            decisions = decision_cache[log_name]
                            results = result_cache[config_name][log_name]
                            result = simulate(decisions, results, durations, mode)
                            key = f"{mode}|{config_name}|{set_name}|{rate}|{log_name}"
                            summary["results"][key] = {
                                key_out: value for key_out, value in result.items()
                                if key_out != "requests"
                            }
                            for request in result["requests"]:
                                handle.write(json.dumps({
                                    "config": config_name,
                                    "vocabulary": set_name,
                                    "rate": rate,
                                    "log": log_name,
                                    **request,
                                }, ensure_ascii=False) + "\n")

    (OUT / "speech_simulation.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "summary": str(OUT / "speech_simulation.json"),
        "timelines": str(TIMELINE_DIR),
        "modes": list(MODES),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
