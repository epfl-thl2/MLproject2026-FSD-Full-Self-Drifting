"""Offline regression tests for the RL review items in note/RL_Algorithm_Review.md.

None of these tests start the emulator. They cover:

1. The cross-lap progress table from the review, plus skipped frames, a
   pre-start reading and reversing back over a gate.
2. Replaying the three recorded teacher trajectories through the tracker.
3. PPO: with a frozen network, recomputing the stored old log probabilities
   must reproduce them, and the buffer must hold the decision-time history.
4. DQN: the formal entry points may only use ``agent.online``.
5. The actor prior must not be re-applied after a behavior-cloning hand-off.
6. Reward: no gate credit at zero progress, and a real finish pays out.

Run from ReinforceLearning/src:

    python rl_review_test.py
"""

from argparse import Namespace
from pathlib import Path
import sys

import numpy as np
import torch

import config
import curriculum
from observation import RaceProgressTracker, race_progress
from reward import RewardCalculator

SPAN = config.CHECKPOINT_SPANS[35]
TEACHER_FILES = (
    "teacher.npz",
    "teacher_clean.npz",
    "teacher_maxframe.npz",
)
DEMO_DIR = Path(__file__).resolve().parent.parent / "demonstrations"


def _telemetry(frame, time_value, lap, cp, **overrides):
    """Build a complete synthetic telemetry snapshot for the reward code."""
    state = {
        "frame": int(frame),
        "generation": 0,
        "track": 35,
        "lap": int(lap),
        "cp": int(cp),
        "race_state": 113,
        "time": int(time_value),
        "isGoingBackwards": 8,
        "speed": 600,
        "coins": 0,
        "hit": 0,
        "boosting": 0,
        "terrainType": 2,
        "courseType": 11,
        "place": 7,
    }
    state.update(overrides)
    return state


def _progress(*pairs):
    tracker = RaceProgressTracker()
    return [tracker.update({"lap": lap, "cp": cp, "track": 35})
            for lap, cp in pairs]


def test_progress_table():
    """The review's cross-lap table must not fabricate a lap."""
    raw = [race_progress({"lap": lap, "cp": cp, "track": 35})
           for lap, cp in ((0, 28), (1, 28), (1, 0), (1, 4))]
    assert raw == [28, 28 + SPAN, SPAN, SPAN + 4], raw

    tracked = _progress((0, 28), (1, 28), (1, 0), (1, 4))
    assert tracked[0] == 28, tracked
    assert tracked[1] == SPAN, tracked
    assert tracked[2] == SPAN, tracked
    assert tracked[3] == SPAN + 4, tracked
    assert max(tracked) < 2 * SPAN, tracked
    print(f"  progress table: raw={raw} tracked={tracked}")


def test_progress_skipped_frames():
    """A sampler that jumps straight past the reset must not invent a lap."""
    tracked = _progress((0, 24), (1, 20))
    assert tracked == [24, SPAN + 20], tracked

    tracked = _progress((0, 28), (2, 0))
    assert tracked[-1] == 2 * SPAN, tracked


def test_progress_prestart_and_reverse():
    """Pre-start readings score nothing; reversing re-crosses without credit."""
    tracker = RaceProgressTracker()
    assert tracker.update({"lap": 2005, "cp": 0, "track": 35}) is None
    assert tracker.update({"lap": 0, "cp": 0, "track": 35}) == 0
    assert tracker.update({"lap": 1, "cp": 0, "track": 35}) == SPAN
    assert tracker.lap_events == 1

    tracker = RaceProgressTracker()
    tracker.update({"lap": 1, "cp": 4, "track": 35})
    tracker.update({"lap": 0, "cp": 28, "track": 35})
    assert tracker.progress == 28, tracker.progress
    assert tracker.update({"lap": 1, "cp": 0, "track": 35}) == SPAN
    # The re-cross counts once; only the initial reading is free.
    assert tracker.lap_events == 1, tracker.lap_events


def test_teacher_trajectories():
    """Replay real recorded laps; every lap event must be a real lap."""
    found = [DEMO_DIR / name for name in TEACHER_FILES]
    existing = [path for path in found if path.exists()]
    if not existing:
        print(f"  teacher trajectories: skipped, none found in {DEMO_DIR}")
        return
    for path in existing:
        data = np.load(path)
        laps = data["laps"].astype(np.int64)
        cps = data["cps"].astype(np.int64)
        tracker = RaceProgressTracker()
        first_valid_lap = None
        last_lap = None
        inflated = 0
        for lap, cp in zip(laps, cps):
            tracker.update({"lap": int(lap), "cp": int(cp), "track": 35})
            if tracker.progress is None:
                continue
            if first_valid_lap is None:
                first_valid_lap = int(lap)
            if tracker.progress > (int(lap) + 1) * SPAN - 1:
                inflated += 1
            last_lap = int(lap)
        assert inflated == 0, f"{path.name}: {inflated} samples claimed a lap"
        if first_valid_lap is not None and last_lap is not None:
            expected_events = last_lap - first_valid_lap
            assert tracker.lap_events == expected_events, (
                f"{path.name}: {tracker.lap_events} lap events, "
                f"expected {expected_events}"
            )
        print(
            f"  {path.name}: samples={len(laps)} start_lap={laps[0]} "
            f"end_lap={last_lap} lap_events={tracker.lap_events} "
            f"final_progress={tracker.progress}"
        )


def test_ppo_ratio_identity():
    """Frozen network: recomputed log probabilities must equal the stored ones."""
    from ppo_agent import PPOAgent, PPOSettings

    settings = PPOSettings(
        features_dim=32, batch_size=4, epochs=1,
        rollout_steps=4, total_timesteps=4,
    )
    agent = PPOAgent(n_actions=18, settings=settings, device="cpu")
    agent.reset_history()
    observation = np.zeros(config.OBSERVATION_SHAPE, dtype=np.uint8)

    # Accelerate first, then force a left turn: the review's "accelerate then
    # turn left" case, where the old code stored the new action as history.
    accelerate_index = 1
    agent.commit_action(accelerate_index)
    assert agent._last_history[accelerate_index] == 1.0

    turn_index = 4
    action, log_prob, value, mask = agent.act(
        observation, forced_action=turn_index
    )
    assert action == turn_index
    agent.store(observation, action, log_prob, value, 0.0, False, 0.0, mask)

    stored_history = agent.buffer.action_histories[-1]
    assert stored_history[accelerate_index] == 1.0, stored_history
    assert stored_history[turn_index] == 0.0, stored_history

    for _ in range(3):
        action, log_prob, value, mask = agent.act(observation)
        agent.store(observation, action, log_prob, value, 0.0, False, 0.0,
                    mask)

    agent.finish_rollout()
    (
        observations,
        action_histories,
        actions,
        old_log_probs,
        _returns,
        _advantages,
        masks,
        rollout_features,
    ) = agent.buffer.tensors(torch.device("cpu"))
    with torch.no_grad():
        recomputed, _entropy, _values = agent.network.evaluate_actions(
            observations,
            action_histories,
            actions,
            masks,
            mix=agent.exploration_mix,
            features=rollout_features,
        )
    ratios = torch.exp(recomputed - old_log_probs)
    max_error = float((ratios - 1.0).abs().max())
    assert max_error < 1e-4, f"probability ratio error {max_error}"
    print(f"  PPO frozen-network ratio max |ratio - 1| = {max_error:.2e}")


def test_gae_episode_boundaries():
    """A truncated episode bootstraps but must not leak into the next one."""
    from ppo_agent import PPORolloutBuffer

    buffer = PPORolloutBuffer(4)
    observation = np.zeros(config.OBSERVATION_SHAPE, dtype=np.uint8)
    history = np.zeros(4, dtype=np.float32)
    mask = np.ones(4, dtype=np.bool_)
    # Two episodes of two steps. The second transition is an external cut:
    # it keeps its bootstrap value but ends the GAE recursion.
    buffer.add(observation, history, 0, 0.0, 0.0, 1.0, False, 2.0, mask,
               episode_end=False)
    buffer.add(observation, history, 0, 0.0, 0.0, 0.0, False, 5.0, mask,
               episode_end=True)
    buffer.add(observation, history, 0, 0.0, 0.0, 0.0, False, 0.0, mask,
               episode_end=False)
    buffer.add(observation, history, 0, 0.0, 0.0, 1.0, True, 0.0, mask,
               episode_end=True)
    _returns, advantages = buffer.compute_gae(gamma=0.5, gae_lambda=1.0)
    expected = np.array([3.25, 2.5, 0.5, 1.0], dtype=np.float32)
    assert np.allclose(advantages, expected, atol=1e-5), advantages
    print(f"  GAE advantages across a cut: {advantages.tolist()}")


def _run_to_finish(mode, jump_from_lap2):
    """Drive a synthetic race to the finish line in one of the two framings."""
    original = config.REWARD_MODE
    config.REWARD_MODE = mode
    try:
        calculator = RewardCalculator()
        calculator.reset(_telemetry(0, 5, 2005, 0))
        lap_total = finish_total = 0.0

        timeline = [
            (60, 10, 0, 0),
            (120, 40, 0, 14),
            (180, 80, 1, 0),
            (240, 120, 2, 0),
            (300, 160, 2, 28),
        ]
        for frame, time_value, lap, cp in timeline:
            _reward, _term, _trunc, info = calculator.update(
                _telemetry(frame, time_value, lap, cp)
            )
            lap_total += float(info["components"].get("lap", 0.0))
            finish_total += float(info["components"].get("finish", 0.0))

        if not jump_from_lap2:
            # Framing B first step: still racing, but the lap counter is 3.
            # The stale carry-over cp belongs to lap 2, so the real position
            # is the start of lap 3, i.e. 3 * span.
            _reward, _term, _trunc, info = calculator.update(
                _telemetry(360, 200, 3, 28)
            )
            lap_total += float(info["components"].get("lap", 0.0))
            finish_total += float(info["components"].get("finish", 0.0))
            assert info.get("progress") == config.TOTAL_LAPS * SPAN, info

        finish_frame = (420, 240, 3, 28)
        reward, term, trunc, info = calculator.update(
            _telemetry(*finish_frame, race_state=117)
        )
        lap_total += float(info["components"].get("lap", 0.0))
        finish_total += float(info["components"].get("finish", 0.0))
        assert term is True, info
        assert trunc is False, info
        assert info["reason"] == "finish", info["reason"]
        final_progress = info["progress"]

        # Re-reading the terminal frame must not pay anything again.
        repeat_reward, repeat_term, repeat_trunc, repeat_info = (
            calculator.update(_telemetry(480, 280, 3, 28, race_state=117))
        )
        assert abs(repeat_reward) < 1e-9, repeat_reward
        assert repeat_info["progress"] == final_progress
        # The episode is still reported as over, whichever flag carries it.
        assert repeat_term or repeat_trunc, (repeat_term, repeat_trunc)
        return {
            "progress": final_progress,
            "lap_total": lap_total,
            "finish_total": finish_total,
            "repeat_reward": repeat_reward,
        }
    finally:
        config.REWARD_MODE = original


def test_finish_frame_direct_jump():
    """(lap=2, cp=28) -> finish must record progress 87 and pay one lap."""
    result = _run_to_finish("reference", jump_from_lap2=True)
    assert result["progress"] == config.TOTAL_LAPS * SPAN, result
    assert abs(result["lap_total"] - 3 * config.REFERENCE_REWARD["lap"]) < 1e-6, result
    assert abs(result["finish_total"] - config.REFERENCE_REWARD["finish"]) < 1e-6, result
    # The per-lap bonus must stay far above the whole-episode clean-step bonus,
    # or a tidy slow lap would beat a fast messy one.
    assert config.REFERENCE_REWARD["lap"] > 430 * (
        config.REWARD_STEP_OFFSET + config.REFERENCE_REWARD["clean_step"]
    )
    print(
        f"  direct jump: progress={result['progress']} "
        f"lap_total={result['lap_total']:.1f} "
        f"finish={result['finish_total']:.1f} "
        f"repeat={result['repeat_reward']:.1f}"
    )


def test_finish_frame_after_lap3():
    """An in-race lap=3 reading must not let the finish frame pay 800 twice."""
    result = _run_to_finish("reference", jump_from_lap2=False)
    assert result["progress"] == config.TOTAL_LAPS * SPAN, result
    # Three laps, each paid exactly once: 800 * 3.
    assert abs(result["lap_total"] - 3 * config.REFERENCE_REWARD["lap"]) < 1e-6, result
    assert abs(result["finish_total"] - config.REFERENCE_REWARD["finish"]) < 1e-6, result
    print(
        f"  lap3 then finish: progress={result['progress']} "
        f"lap_total={result['lap_total']:.1f} "
        f"finish={result['finish_total']:.1f} "
        f"repeat={result['repeat_reward']:.1f}"
    )


def test_finish_frame_custom_mode():
    """The same terminal-frame progress fix must hold in custom mode."""
    result = _run_to_finish("custom", jump_from_lap2=True)
    assert result["progress"] == config.TOTAL_LAPS * SPAN, result
    assert result["finish_total"] > 0, result
    print(
        f"  custom mode: progress={result['progress']} "
        f"lap_total={result['lap_total']:.2f} "
        f"finish={result['finish_total']:.2f}"
    )


def test_curriculum_checkpoint_round_trip():
    """A checkpoint must carry target, floor and streak counters."""
    import tempfile
    from pathlib import Path as _Path

    from ppo_agent import PPOAgent, PPOSettings
    import train_ppo

    settings = PPOSettings(features_dim=32, batch_size=2, epochs=1,
                           rollout_steps=2, total_timesteps=2)
    agent = PPOAgent(n_actions=18, settings=settings, device="cpu")
    extra = {
        "target_cp": 8,
        "target_progress": 8,
        "curriculum_floor": 4,
        "curriculum_successes": 2,
        "curriculum_failures": 0,
    }
    with tempfile.TemporaryDirectory() as directory:
        path = _Path(directory) / "ppo_curriculum.pt"
        agent.save(path, extra=extra)
        loaded = PPOAgent(n_actions=18, settings=settings, device="cpu")
        checkpoint = loaded.load_policy(path)

    restored = train_ppo.restore_curriculum(
        checkpoint.get("extra", {}), default_floor=4
    )
    assert restored["target"] == 8, restored
    assert restored["floor"] == 4, restored
    assert restored["successes"] == 2, restored
    assert restored["failures"] == 0, restored

    # Default command-line target is 4; restoring must still yield 8.
    assert restored["target"] != config.CURRICULUM_TARGET_CP

    # One more success after resuming promotes the curriculum.
    successes = restored["successes"] + 1
    assert successes >= config.CURRICULUM_PROMOTION_SUCCESSES, successes

    # A legacy checkpoint has no counters but keeps its target.
    legacy = train_ppo.restore_curriculum({"target_progress": 8}, 4)
    assert legacy["target"] == 8, legacy
    assert legacy["successes"] == 0, legacy
    assert legacy["failures"] == 0, legacy

    # A fresh run still starts from the configured checkpoint target.
    fresh = train_ppo.restore_curriculum({}, 4)
    assert fresh["target"] == config.CURRICULUM_TARGET_CP, fresh
    assert fresh["floor"] == config.CURRICULUM_TARGET_CP, fresh
    print(
        f"  curriculum: restored={restored} legacy={legacy} "
        f"fresh_floor={fresh['floor']} next_successes={successes}"
    )


def test_post_turn_accel_duration():
    """The duration table from the hand-off, and the frame counts."""
    resolve = config.resolve_action_duration
    frames = config.action_frames

    turn = config.FIXED_ACTION_DURATIONS["turn_left"]
    accelerate = config.FIXED_ACTION_DURATIONS["accelerate"]
    post_turn = config.POST_TURN_ACCEL_SECONDS
    assert turn == 0.3, turn
    assert accelerate == 0.8, accelerate
    assert resolve("turn_left") == turn
    for turning in config.TURN_ACTIONS:
        assert resolve("accelerate", turning) == post_turn
    assert resolve("accelerate", "turn_left") != resolve("accelerate")

    assert frames(turn) == 18, frames(turn)
    assert frames(accelerate) == 48, frames(accelerate)
    assert frames(post_turn) == 12, frames(post_turn)

    def sequence(actions):
        previous = None
        result = []
        for action in actions:
            result.append(resolve(action, previous))
            previous = action
        return result

    assert sequence(["accelerate", "accelerate"]) == [0.8, 0.8]
    assert sequence(["turn_left", "accelerate", "accelerate"]) == [
        turn, post_turn, 0.8
    ]
    assert sequence(["turn_right", "turn_right", "accelerate"]) == [
        turn, turn, post_turn
    ]
    assert sequence(["reverse_left_turn", "accelerate"]) == [turn, post_turn]
    assert sequence(["reverse_right_turn", "accelerate"]) == [turn, post_turn]
    print(
        f"  post-turn accel: turn {turn}s={frames(turn)}f, "
        f"accel {accelerate}s={frames(accelerate)}f, "
        f"post-turn {post_turn}s={frames(post_turn)}f"
    )


def test_curriculum_full_race_phase():
    """Mastering 84 enters full race; a finish there is a success."""
    state = curriculum.initial_state(config.CURRICULUM_FULL_RACE_AFTER)
    assert state["phase"] == config.CURRICULUM_PHASE_CHECKPOINT
    assert state["target"] == config.CURRICULUM_FULL_RACE_AFTER

    for _ in range(config.CURRICULUM_PROMOTION_SUCCESSES):
        state, event = curriculum.record(state, True)
    assert event["type"] == "advance", event
    assert state["phase"] == config.CURRICULUM_PHASE_FULL_RACE, state
    assert state["target"] is None, state

    # Three real finishes in the final phase are all successes.
    for _ in range(3):
        success = curriculum.is_success(
            state, True, False, "finish", False
        )
        assert success is True
        state, event = curriculum.record(state, success)
    assert state["phase"] == config.CURRICULUM_PHASE_FULL_RACE
    assert state["target"] is None
    assert state["failures"] == 0, state

    # Progress has reached 87 but the finish signal has not arrived: the
    # episode must continue, not count as anything.
    assert curriculum.is_success(state, False, False, None, False) is False

    # A truncation whose progress crossed the threshold is still a failure.
    checkpoint = curriculum.initial_state(config.CURRICULUM_FULL_RACE_AFTER)
    assert curriculum.is_success(
        checkpoint, False, True, "time_limit", True
    ) is False
    assert curriculum.is_success(
        checkpoint, True, False, "target_cp_reached", True
    ) is True

    # Restart keeps the final phase.
    restored = curriculum.restore(curriculum.to_extra(state), 4)
    assert restored["phase"] == config.CURRICULUM_PHASE_FULL_RACE, restored
    assert restored["target"] is None, restored

    # Legacy checkpoints store the unreachable 88; it maps to full race.
    legacy = curriculum.restore({"target_progress": 88}, 4)
    assert legacy["phase"] == config.CURRICULUM_PHASE_FULL_RACE, legacy
    assert legacy["target"] is None, legacy
    print(
        f"  curriculum: full-race phase reached, 3 finishes counted, "
        f"legacy 88 -> {legacy['phase']}"
    )


def test_curriculum_streak_resume():
    """Target 8 with two successes resumes and promotes to 12 on the third."""
    # Build the state the way a real run reaches it: start at the floor of 4
    # and advance to 8, then collect two successes there. Calling
    # initial_state(8) would model a run that *started* at 8, which also
    # raises the floor to 8.
    state = curriculum.initial_state(config.CURRICULUM_TARGET_CP)
    assert state["floor"] == 4, state
    for _ in range(config.CURRICULUM_PROMOTION_SUCCESSES):
        state, _ = curriculum.record(state, True)
    assert state["target"] == 8, state
    assert state["floor"] == 4, state
    assert state["successes"] == 0, state

    state, _ = curriculum.record(state, True)
    state, _ = curriculum.record(state, True)
    assert state["successes"] == 2, state

    restored = curriculum.restore(curriculum.to_extra(state), 8)
    assert restored["target"] == 8, restored
    assert restored["successes"] == 2, restored
    assert restored["floor"] == 4, restored

    restored, event = curriculum.record(restored, True)
    assert event["type"] == "advance", event
    assert restored["target"] == 12, restored
    assert restored["successes"] == 0, restored
    print(f"  curriculum streak: 2/3 -> target {restored['target']}")


def test_backwards_termination():
    """Only a wrong-way heading terminates; reversing is legal."""
    original_mode = config.REWARD_MODE
    config.REWARD_MODE = "reference"
    try:
        # 0 and 8 are the normal heading values and must not terminate.
        for flag in (0, 8):
            calculator = RewardCalculator()
            calculator.reset(_telemetry(0, 5, 2005, 0))
            calculator.update(_telemetry(60, 10, 0, 0))
            _r, terminated, _t, info = calculator.update(
                _telemetry(120, 20, 0, 4, isGoingBackwards=flag)
            )
            assert terminated is False, (flag, info)
            assert info.get("reason") != "backwards_terminated", (flag, info)

        # The reverse-turn actions are brake+steer: heading stays normal while
        # the speed goes negative. That must not be treated as a wrong-way turn.
        for flag in (0, 8):
            calculator = RewardCalculator()
            calculator.reset(_telemetry(0, 5, 2005, 0))
            calculator.update(_telemetry(60, 10, 0, 0))
            calculator.backwards_streak = 0
            reward, terminated, _t, info = calculator.update(
                _telemetry(
                    120, 20, 0, 4, isGoingBackwards=flag, speed=-240
                )
            )
            assert terminated is False, (flag, info)
            assert info["isGoingBackwards"] == flag, info
            assert info["backwards_streak"] == 0, info
            # Reversing no longer pays anything, but it is not punished either;
            # it simply collects no gate or lap bonus.
            assert info["components"]["backwards"] == 0.0, info

        # 16 and 24 are wrong-way and terminate after GRACE decisions.
        grace = config.BACKWARDS_TERMINATION_GRACE
        for flag in (16, 24):
            calculator = RewardCalculator()
            calculator.reset(_telemetry(0, 5, 2005, 0))
            calculator.update(_telemetry(60, 10, 0, 0))
            reward = terminated = info = None
            frame = 120
            time_value = 20
            # Every decision before the last one must keep the episode alive.
            for step in range(grace - 1):
                reward, terminated, _t, info = calculator.update(
                    _telemetry(
                        frame, time_value, 0, 4, isGoingBackwards=flag,
                    )
                )
                assert terminated is False, (flag, step, info)
                assert info["backwards_streak"] == step + 1, (flag, info)
                frame += 60
                time_value += 10
            reward, terminated, _t, info = calculator.update(
                _telemetry(frame, time_value, 0, 4, isGoingBackwards=flag)
            )
            assert terminated is True, (flag, info)
            assert info["reason"] == "backwards_terminated", (flag, info)
            assert info["isGoingBackwards"] == flag, info
            assert info["backwards_streak"] == grace, info
            # Termination pays the -100 terminal penalty plus the step offset.
            expected = (
                config.BACKWARDS_TERMINATION_PENALTY
                + config.REWARD_STEP_OFFSET
            )
            assert abs(reward - expected) < 1e-6, (reward, expected)
        print(
            f"  backwards: 0/8 normal (even while reversing), "
            f"16/24 terminate after {grace} decisions at reward {expected}"
        )
    finally:
        config.REWARD_MODE = original_mode


def test_reward_has_no_free_income():
    """Crawling safely with no gate progress must not earn positive reward."""
    reference = config.REFERENCE_REWARD
    # Wall contact is charged, but must stay far cheaper than a wrong-way turn.
    assert reference["wall"] < 0.0, reference["wall"]
    assert abs(reference["wall"]) < abs(config.BACKWARDS_TERMINATION_PENALTY) / 10
    for name in ("terrain", "backwards", "clean_step"):
        assert reference[name] == 0.0, (name, reference[name])
    assert reference["time"] < 0.0 and reference["time"] > -0.1, reference["time"]
    weight_negative = {
        name: value for name, value in config.REWARD_WEIGHTS.items()
        if isinstance(value, (int, float)) and value < 0
    }
    assert not weight_negative, weight_negative
    assert config.REWARD_STEP_OFFSET == 0.0, config.REWARD_STEP_OFFSET
    assert config.REWARD_WEIGHTS["speed"] == 0.0, "speed bonus must be off"

    original_mode = config.REWARD_MODE
    config.REWARD_MODE = "reference"
    try:
        calculator = RewardCalculator()
        calculator.reset(_telemetry(0, 5, 2005, 0))
        calculator.update(_telemetry(60, 10, 0, 0))  # arm the race baseline

        # The step that follows the baseline is the start-line crossing itself.
        # It is the only milestone reachable before cp=4, so it pays once.
        reward, terminated, truncated, info = calculator.update(
            _telemetry(120, 20, 0, 0, speed=200)
        )
        start_bonus = config.REFERENCE_REWARD["start"]
        assert abs(reward - start_bonus) < 1e-6, (reward, info["components"])
        assert info["components"]["start"] == start_bonus, info
        assert terminated is False

        # Crossing again must not pay a second time.
        reward, _t, _tr, info = calculator.update(
            _telemetry(180, 30, 0, 0, speed=200)
        )
        assert reward <= 0.0, (reward, info["components"])
        assert info["components"]["start"] == 0.0, info

        frame, time_value = 240, 40
        steps = 0
        total = 0.0
        cut_reason = None
        # Safe terrain, correct heading, speed varying but never advancing.
        for step in range(60):
            speed = 100 + (step % 3) * 80
            reward, terminated, truncated, info = calculator.update(
                _telemetry(
                    frame, time_value, 0, 0,
                    speed=speed, terrainType=2, hit=0,
                )
            )
            steps += 1
            total += reward
            # A crawling step may collect the tiny time term, but never a gain.
            assert reward <= 0.0, (step, reward, info["components"])
            assert terminated is False, info
            frame += 60
            time_value += 30
            if truncated:
                cut_reason = info["reason"]
                break

        assert cut_reason == "no_progress_timeout", (cut_reason, steps)
        assert total <= 0.0, total
        assert total > -5.0, total
        # 60 frames per step is about one simulated second per step.
        expected = reference["no_progress_seconds"]
        assert abs(steps - expected) <= 2, (steps, expected)
        print(
            f"  no free income: start paid {start_bonus:.0f} once, "
            f"then {steps} crawl steps totalled {total:.1f}, "
            f"cut by {cut_reason}"
        )
    finally:
        config.REWARD_MODE = original_mode


def test_wall_costs_five_per_collision():
    """A new collision edge costs 5 and does not end the episode."""
    original_mode = config.REWARD_MODE
    config.REWARD_MODE = "reference"
    try:
        calculator = RewardCalculator()
        calculator.reset(_telemetry(0, 5, 2005, 0))
        calculator.update(_telemetry(60, 10, 0, 0))
        calculator.update(_telemetry(90, 15, 0, 0))  # spend the start bonus

        # hit rises 0 -> 1 on this step: one collision edge.
        reward, terminated, _t, info = calculator.update(
            _telemetry(120, 20, 0, 0, hit=1, speed=300)
        )
        assert info["components"]["wall"] == config.REFERENCE_REWARD["wall"], info
        assert info["components"]["wall"] == -5.0, info
        assert terminated is False, info
        assert abs(reward - (-5.0)) < 1e-6, reward

        # Staying in contact must not charge again.
        reward, terminated, _t, info = calculator.update(
            _telemetry(180, 30, 0, 0, hit=1, speed=300)
        )
        assert info["components"]["wall"] == 0.0, info
        assert terminated is False, info
        print("  wall: first contact -5, sustained contact 0, no termination")
    finally:
        config.REWARD_MODE = original_mode


def test_gate_credit_paid_once():
    """A new gate pays once; re-entering it pays nothing."""
    original_mode = config.REWARD_MODE
    config.REWARD_MODE = "reference"
    try:
        calculator = RewardCalculator()
        calculator.reset(_telemetry(0, 5, 2005, 0))
        calculator.update(_telemetry(60, 10, 0, 0))
        # Spend the one-off start bonus first so this test isolates gate credit.
        _r, _t, _tr, info = calculator.update(
            _telemetry(90, 15, 0, 0)
        )
        assert info["components"]["start"] > 0, info

        reward, _t, _tr, info = calculator.update(
            _telemetry(120, 20, 0, 4)
        )
        once = float(info["components"]["progress"])
        assert once > 0, info
        assert reward == once, (reward, once)

        # Staying on the same gate, then leaving and returning to it. The tiny
        # time term may apply, so these must not show a positive gain.
        reward, _t, _tr, info = calculator.update(
            _telemetry(180, 30, 0, 4)
        )
        assert reward <= 0.0, (reward, info["components"])
        assert info["components"]["progress"] == 0.0, info
        calculator.update(_telemetry(240, 40, 0, 0))
        reward, _t, _tr, info = calculator.update(
            _telemetry(300, 50, 0, 4)
        )
        assert reward <= 0.0, (reward, info["components"])
        assert info["components"]["progress"] == 0.0, info
        print(f"  gate credit: first pass {once:.0f}, re-entry 0")
    finally:
        config.REWARD_MODE = original_mode


def test_backwards_before_baseline():
    """Wrong-way check runs before the progress baseline is established.

    A pre-start snapshot reports lap=2005 and cp=0, so the progress tracker has
    no value. The heading check must still fire on that very decision step,
    which means it has to run before the ``progress is None`` branch.
    """
    original_mode = config.REWARD_MODE
    config.REWARD_MODE = "reference"
    try:
        # lap=2005 (pre-start), timer advancing, heading 16 or 24, positive speed.
        grace = config.BACKWARDS_TERMINATION_GRACE
        for heading in (16, 24):
            calculator = RewardCalculator()
            calculator.reset(_telemetry(0, 5, 2005, 0))
            terminated = False
            reward = info = None
            for step in range(grace):
                reward, terminated, truncated, info = calculator.update(
                    _telemetry(
                        60 + step * 60, 12 + step * 8, 2005, 0,
                        isGoingBackwards=heading, speed=300,
                    )
                )
                if step < grace - 1:
                    assert terminated is False, (heading, step, info)
            assert terminated is True, (heading, info)
            assert truncated is False, (heading, info)
            assert info["reason"] == "backwards_terminated", (heading, info)
            assert info["isGoingBackwards"] == heading, info
            assert info["backwards_streak"] == grace, info
            expected = (
                config.BACKWARDS_TERMINATION_PENALTY
                + config.REWARD_STEP_OFFSET
            )
            assert abs(reward - expected) < 1e-6, (reward, expected)

        # The first lap=0 reading is itself wrong-way: it must terminate rather
        # than be swallowed by a "race_started" baseline return.
        calculator = RewardCalculator()
        calculator.reset(_telemetry(0, 5, 2005, 0))
        terminated = False
        reward = info = None
        for step in range(grace):
            reward, terminated, _t, info = calculator.update(
                _telemetry(
                    60 + step * 60, 12 + step * 8, 0, 0,
                    isGoingBackwards=16, speed=300,
                )
            )
        assert terminated is True, info
        assert info["reason"] == "backwards_terminated", info
        assert info["reason"] != "race_started", info

        # Same pre-start conditions, heading 8 with negative speed: a legal
        # reverse-turn recovery. It must not take the immediate-stop path, and
        # on the first valid reading it becomes the baseline instead.
        calculator = RewardCalculator()
        calculator.reset(_telemetry(0, 5, 2005, 0))
        reward, terminated, truncated, info = calculator.update(
            _telemetry(60, 12, 2005, 0, isGoingBackwards=8, speed=-240)
        )
        assert terminated is False, info
        assert truncated is False, info
        assert info["reason"] != "backwards_terminated", info
        assert info["reason"] == "waiting_for_start_line", info
        assert info["isGoingBackwards"] == 8, info
        assert info["backwards_streak"] == 0, info
        print(
            f"  pre-baseline heading: 16 terminates after {grace} decisions, "
            "8 with reverse speed does not"
        )

        # And in an established race the same pair must behave identically:
        # the wrong-way heading needs the full grace to terminate, the reverse
        # heading never terminates.
        calculator = RewardCalculator()
        calculator.reset(_telemetry(0, 5, 2005, 0))
        calculator.update(_telemetry(60, 10, 0, 0))
        terminated = False
        for step in range(grace):
            _r, terminated, _t, info = calculator.update(
                _telemetry(
                    120 + step * 60, 20 + step * 10, 0, 4,
                    isGoingBackwards=16, speed=300,
                )
            )
            if step < grace - 1:
                assert terminated is False, (step, info)
        assert terminated is True, info
        assert info["reason"] == "backwards_terminated", info

        calculator = RewardCalculator()
        calculator.reset(_telemetry(0, 5, 2005, 0))
        calculator.update(_telemetry(60, 10, 0, 0))
        for step in range(grace):
            _r, terminated, _t, info = calculator.update(
                _telemetry(
                    120 + step * 60, 20 + step * 10, 0, 4,
                    isGoingBackwards=8, speed=300,
                )
            )
            assert terminated is False, (step, info)
        assert info["backwards_streak"] == 0, info
    finally:
        config.REWARD_MODE = original_mode


def test_observation_features():
    """The scalar vector must actually encode speed, heading and progress."""
    from observation import observation_features

    assert config.OBSERVATION_FEATURE_DIM == 6
    assert len(config.OBSERVATION_FEATURE_NAMES) == 6

    still = {
        "speed": 0, "isGoingBackwards": 0, "lap": 0,
        "time": 0, "track": 35,
    }
    fast = dict(still, speed=1200)
    slow_vec = observation_features(still, progress=0)
    fast_vec = observation_features(fast, progress=0)
    assert slow_vec.shape == (6,), slow_vec.shape
    assert slow_vec.dtype == np.float32
    assert fast_vec[0] > slow_vec[0], (slow_vec, fast_vec)
    assert abs(fast_vec[0] - 1.0) < 1e-6, fast_vec

    # Wrong-way heading is visible even when the speed is unchanged.
    wrong = dict(still, isGoingBackwards=24)
    wrong_vec = observation_features(wrong, progress=0)
    assert wrong_vec[1] > slow_vec[1], (slow_vec, wrong_vec)
    assert abs(wrong_vec[1] - 1.0) < 1e-6, wrong_vec

    # Pre-start lap=2005 must not leak into the lap slot as a huge value.
    prestart = dict(still, lap=2005)
    assert observation_features(prestart, progress=None)[3] == 0.0

    half = observation_features(still, progress=config.MAX_RACE_PROGRESS // 2)
    assert 0.4 < half[2] < 0.6, half
    full = observation_features(still, progress=config.MAX_RACE_PROGRESS)
    assert abs(full[2] - 1.0) < 1e-6, full

    # A stalled episode reports its own progress toward the timeout.
    stalled = observation_features(
        still, progress=0, no_progress_seconds=10.0
    )
    assert 0.4 < stalled[5] < 0.6, stalled
    print(
        "  observation features: speed/heading/progress all encoded, "
        f"dim={config.OBSERVATION_FEATURE_DIM}"
    )


def test_ppo_uses_features():
    """Different scalar inputs must change the action distribution."""
    from ppo_agent import PPOAgent, PPOSettings

    settings = PPOSettings(
        features_dim=32, batch_size=2, epochs=1,
        rollout_steps=2, total_timesteps=2,
    )
    agent = PPOAgent(n_actions=18, settings=settings, device="cpu")
    observation = np.zeros(config.OBSERVATION_SHAPE, dtype=np.uint8)
    agent.reset_history()
    agent.act(observation, features=np.zeros(6, dtype=np.float32))
    slow = agent.last_model_probabilities.copy()
    agent.reset_history()
    agent.act(observation, features=np.ones(6, dtype=np.float32))
    fast = agent.last_model_probabilities.copy()
    assert not np.allclose(slow, fast), "features had no effect on the policy"

    # The buffer must round-trip them so the update sees the same inputs.
    agent.reset_history()
    feature_vector = np.linspace(0, 1, 6, dtype=np.float32)
    action, log_prob, value, mask = agent.act(
        observation, features=feature_vector
    )
    agent.store(
        observation, action, log_prob, value, 0.0, False, 0.0, mask,
        features=feature_vector,
    )
    stored = agent.buffer.features[-1]
    assert np.allclose(stored, feature_vector), stored
    assert agent.buffer.feature_dim == config.OBSERVATION_FEATURE_DIM
    print(
        f"  PPO features: policy reacts to input, buffer stores "
        f"{agent.buffer.feature_dim} values"
    )


def test_exploration_mix_schedule():
    """The mixture must anneal and stay inside [end, start]."""
    start = config.exploration_mix(0)
    mid = config.exploration_mix(config.POLICY_EXPLORATION_ANNEAL_STEPS // 2)
    end = config.exploration_mix(config.POLICY_EXPLORATION_ANNEAL_STEPS * 10)
    assert abs(start - config.POLICY_EXPLORATION_MIX_START) < 1e-12, start
    assert abs(end - config.POLICY_EXPLORATION_MIX_END) < 1e-12, end
    assert end <= mid <= start, (start, mid, end)
    assert config.POLICY_EXPLORATION_MIX_END < 0.1, config.POLICY_EXPLORATION_MIX_END
    print(f"  exploration mix: {start} -> {mid:.4f} -> {end}")


def test_dqn_entry_attributes():
    """The formal entry points must read the online network's history size."""
    from agent import DQNAgent, DQNSettings

    settings = DQNSettings(buffer_size=8, batch_size=2, learning_starts=1)
    agent = DQNAgent(n_actions=18, settings=settings, device="cpu")
    assert agent.online.action_history_size == 18
    try:
        agent.network
    except AttributeError:
        pass
    else:
        raise AssertionError("DQNAgent must not expose .network")

    for name in ("train.py", "evaluate.py"):
        source = (Path(__file__).resolve().parent / name).read_text(
            encoding="utf-8"
        )
        assert "agent.network" not in source, f"{name} still reads agent.network"

    agent.replay.add(
        np.zeros(config.OBSERVATION_SHAPE, dtype=np.uint8),
        np.zeros(18, dtype=np.uint8),
        0,
        1.0,
        np.zeros(config.OBSERVATION_SHAPE, dtype=np.uint8),
        np.zeros(18, dtype=np.uint8),
        np.ones(18, dtype=np.bool_),
        False,
    )
    assert agent.replay.size == 1
    agent.replay.clear()
    assert agent.replay.size == 0
    print("  DQN entry points: online-only access, replay.clear() works")


def test_policy_reset_required():
    """A behavior-cloning checkpoint must keep its action head."""
    import train_ppo

    bc = Namespace(resume=None, bc_init="bc.pt")
    scratch = Namespace(resume=None, bc_init=None)
    resumed = Namespace(resume="ppo.pt", bc_init=None)

    assert train_ppo.policy_reset_required(bc) is False
    assert train_ppo.policy_reset_required(scratch) is True
    assert train_ppo.policy_reset_required(
        resumed, {"checkpoint_version": 14}
    ) is False
    assert train_ppo.policy_reset_required(
        resumed, {"checkpoint_version": 1}
    ) is True
    print("  actor prior: skipped for --bc-init, applied from scratch")


def test_reward_baseline_and_finish():
    """Zero progress pays nothing; a real finish pays out."""
    original_mode = config.REWARD_MODE
    try:
        for mode in ("reference", "custom"):
            config.REWARD_MODE = mode
            calculator = RewardCalculator()
            calculator.reset(_telemetry(0, 5, 2005, 0))

            _reward, _term, _trunc, info = calculator.update(
                _telemetry(60, 10, 0, 0)
            )
            assert info.get("progress") == 0, info.get("progress")
            assert abs(_reward) < 1e-6, f"{mode}: start reward {_reward}"

            _reward, _term, _trunc, info = calculator.update(
                _telemetry(120, 60, 0, 4)
            )
            assert info["progress"] == 4, info["progress"]
            assert info["components"]["progress"] > 0, info["components"]

            # Lap counter moves with the stale checkpoint number still set.
            _reward, _term, _trunc, info = calculator.update(
                _telemetry(180, 110, 1, 28)
            )
            assert info["progress"] == SPAN, info["progress"]
            assert info["progress"] < 2 * SPAN

            _reward, _term, _trunc, info = calculator.update(
                _telemetry(240, 160, 3, 0, race_state=117)
            )
            assert _term is True, info
            assert info["reason"] == "finish", info["reason"]
            assert _reward > 0, f"{mode}: finish reward {_reward}"
            print(
                f"  reward[{mode}]: finish reward={_reward:.1f} "
                f"reason={info['reason']}"
            )
    finally:
        config.REWARD_MODE = original_mode


def main():
    tests = (
        test_progress_table,
        test_progress_skipped_frames,
        test_progress_prestart_and_reverse,
        test_teacher_trajectories,
        test_gae_episode_boundaries,
        test_exploration_mix_schedule,
        test_ppo_ratio_identity,
        test_dqn_entry_attributes,
        test_policy_reset_required,
        test_reward_baseline_and_finish,
        test_finish_frame_direct_jump,
        test_finish_frame_after_lap3,
        test_finish_frame_custom_mode,
        test_curriculum_checkpoint_round_trip,
        test_post_turn_accel_duration,
        test_curriculum_full_race_phase,
        test_curriculum_streak_resume,
        test_backwards_termination,
        test_backwards_before_baseline,
        test_observation_features,
        test_ppo_uses_features,
        test_reward_has_no_free_income,
        test_wall_costs_five_per_collision,
        test_gate_credit_paid_once,
    )
    failures = 0
    for test in tests:
        print(f"{test.__name__}:")
        try:
            test()
        except AssertionError as error:
            failures += 1
            print(f"  FAILED: {error}")
        except Exception as error:  # noqa: BLE001 - report and continue
            failures += 1
            print(f"  ERROR: {type(error).__name__}: {error}")
    if failures:
        print(f"\n{failures} test(s) failed")
        return 1
    print("\nAll review regression tests passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
