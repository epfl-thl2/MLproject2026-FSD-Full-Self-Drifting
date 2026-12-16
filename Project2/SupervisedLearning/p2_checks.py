"""P2 scheduler unit checks (no mGBA, no real TTS)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

SUPERVISED_DIR = Path(__file__).resolve().parent
AUDIO_REPO = SUPERVISED_DIR.parent
for path in (SUPERVISED_DIR, AUDIO_REPO):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import in_game_audio_demo as demo  # noqa: E402


def main() -> int:
    report = {}
    scheduler = demo.AdviceScheduler(
        min_interval=1.0, phrase_seconds=1.5, expiry=1.2
    )
    report["first_left"] = scheduler.update("left", 33, 0.0, False)
    report["right_busy"] = scheduler.update("right", 17, 0.5, False)
    report["right_after_busy"] = scheduler.update("right", 17, 1.6, False)
    report["right_duplicate"] = scheduler.update("right", 17, 1.7, False)
    report["left_after_cooldown"] = scheduler.update("left", 33, 3.2, False)
    report["clear"] = scheduler.update(None, None, 3.3, False)

    active = demo.AdviceScheduler(
        min_interval=1.0, phrase_seconds=1.5, expiry=1.2
    )
    report["active_block"] = active.update("left", 33, 0.0, True)
    report["active_release"] = active.update("left", 33, 1.0, False)

    vision = demo.AdviceScheduler(
        min_interval=1.0, phrase_seconds=1.5, expiry=1.2
    )
    updates = []
    for index in range(10):
        updates.append(
            vision.update("left", 33, index * 0.1, True)[0]
        )
    report["vision_updates_while_busy"] = updates

    report["text"] = {
        "left": demo.scheduler_text(33, "turns"),
        "right": demo.scheduler_text(17, "turns"),
        "straight_turns": demo.scheduler_text(1, "turns"),
        "straight_all": demo.scheduler_text(1, "all"),
    }
    report["hybrid"] = {
        "v8_straight_pd_uncertain": demo.hybrid_direction(
            "straight", "uncertain", None, False, 0.5
        ),
        "v8_straight_pd_strong_left": demo.hybrid_direction(
            "straight", "left", -0.6, True, 0.5
        ),
        "v8_uncertain_pd_strong_right": demo.hybrid_direction(
            "uncertain", "right", 0.6, True, 0.5
        ),
        "v8_top_straight_pd_right": demo.hybrid_direction(
            "uncertain", "right", 0.6, True, 0.5, v8_top="straight"
        ),
        "v8_top_left_pd_right": demo.hybrid_direction(
            "uncertain", "right", 0.6, True, 0.5, v8_top="left"
        ),
        "opposite_turns": demo.hybrid_direction(
            "left", "right", 0.6, True, 0.5
        ),
        "v8_left_pd_straight": demo.hybrid_direction(
            "left", "straight", 0.0, True, 0.5
        ),
    }

    expected = {
        "first_left": (True, "spoken", 33),
        "right_busy": (False, "busy", None),
        "right_after_busy": (True, "spoken", 17),
        "right_duplicate": (False, "duplicate", None),
        "left_after_cooldown": (True, "spoken", 33),
        "clear": (False, "no_candidate", None),
        "active_block": (False, "busy", None),
        "active_release": (True, "spoken", 33),
        "vision_updates_while_busy": [False] * 10,
        "text": {
            "left": "Left",
            "right": "Right",
            "straight_turns": None,
            "straight_all": "Accelerate",
        },
        "hybrid": {
            "v8_straight_pd_uncertain": ("straight", False),
            "v8_straight_pd_strong_left": ("straight", False),
            "v8_uncertain_pd_strong_right": ("right", False),
            "v8_top_straight_pd_right": ("uncertain", False),
            "v8_top_left_pd_right": ("uncertain", True),
            "opposite_turns": ("uncertain", True),
            "v8_left_pd_straight": ("left", False),
        },
    }
    report["passed"] = report == expected
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
