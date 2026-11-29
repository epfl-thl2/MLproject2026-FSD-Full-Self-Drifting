"""Curriculum phase and streak bookkeeping shared by PPO and DQN.

The curriculum used to advance a numeric checkpoint target by 4 forever. Once
84 is mastered the next target is 88, but the finish line's progress is only
87, so 88 can never be reached. Three consecutive real finishes were therefore
recorded as three failures and the target rolled back to 84.

The fix is a phase split:

* ``checkpoint``: the old behaviour, ending early when the target is reached.
  A success is a normal target termination, or an actual race finish. A
  truncation never counts, even when the same step happens to report a
  progress value past the threshold - the reason reported by the environment
  decides.
* ``full_race``: entered after mastering 84. There is no numeric target and no
  early stop; the only success is the game's own ``reason == "finish"``.

Both algorithms persist this state through :func:`to_extra` and read it back
with :func:`restore`.
"""

import config


def phase_for_target(target):
    """Return the phase implied by a stored target value."""
    if target is None:
        return config.CURRICULUM_PHASE_FULL_RACE
    target = int(target)
    if target in config.CURRICULUM_LEGACY_FULL_RACE_TARGETS:
        return config.CURRICULUM_PHASE_FULL_RACE
    if target > config.CURRICULUM_FULL_RACE_AFTER:
        return config.CURRICULUM_PHASE_FULL_RACE
    return config.CURRICULUM_PHASE_CHECKPOINT


def initial_state(default_target=None):
    """State for a brand-new run; starts at the configured checkpoint target."""
    target = (
        config.CURRICULUM_TARGET_CP
        if default_target is None else int(default_target)
    )
    return {
        "phase": phase_for_target(target),
        "target": target,
        "floor": target,
        "successes": 0,
        "failures": 0,
    }


def restore(extra, default_target=None):
    """Rebuild the curriculum state from checkpoint metadata.

    Old checkpoints predate the phase field and the streak counters. A stored
    target is honoured; a target that maps to full-race (the unreachable 88)
    becomes a phase with no numeric target; missing counters start at zero.
    """
    extra = extra or {}
    stored_target = extra.get("target_progress")
    if stored_target is None:
        stored_target = extra.get("target_cp")

    if stored_target is None:
        if extra.get("curriculum_phase") == config.CURRICULUM_PHASE_FULL_RACE:
            state = initial_state(default_target)
            state["phase"] = config.CURRICULUM_PHASE_FULL_RACE
            state["target"] = None
            state["floor"] = min(
                state["floor"], config.CURRICULUM_FULL_RACE_AFTER
            )
            return state
        return initial_state(default_target)

    stored_target = int(stored_target)
    phase = extra.get("curriculum_phase") or phase_for_target(stored_target)
    target = None if phase == config.CURRICULUM_PHASE_FULL_RACE else stored_target

    default_floor = (
        config.CURRICULUM_TARGET_CP
        if default_target is None else int(default_target)
    )
    floor = int(extra.get("curriculum_floor", default_floor))
    ceiling = (
        config.CURRICULUM_FULL_RACE_AFTER
        if target is None else target
    )
    return {
        "phase": phase,
        "target": target,
        "floor": min(floor, ceiling),
        "successes": int(extra.get("curriculum_successes", 0)),
        "failures": int(extra.get("curriculum_failures", 0)),
    }


def is_success(state, terminated, truncated, reason, target_reached):
    """Decide whether one finished episode counts as a curriculum success."""
    if reason == "finish":
        return True
    if state["phase"] == config.CURRICULUM_PHASE_FULL_RACE:
        return False
    if truncated or not terminated:
        # A time limit or stuck cut is not a completion, whatever the
        # progress counter happened to read on that step.
        return False
    return bool(target_reached)


def record(state, success):
    """Apply one episode outcome.

    Returns ``(new_state, event)``. ``event`` is a dict describing what changed
    so the caller can log it; the state itself stays a plain dict so it can be
    written straight into checkpoint metadata.
    """
    state = dict(state)
    state["successes"] = int(state.get("successes", 0))
    state["failures"] = int(state.get("failures", 0))

    if success:
        state["successes"] += 1
        state["failures"] = 0
        if state["successes"] < config.CURRICULUM_PROMOTION_SUCCESSES:
            return state, {"type": "success", "streak": state["successes"]}
        streak = state["successes"]
        state["successes"] = 0
        if state["phase"] == config.CURRICULUM_PHASE_CHECKPOINT:
            previous = state["target"]
            candidate = int(previous) + config.CURRICULUM_CP_INCREMENT
            if candidate > config.CURRICULUM_FULL_RACE_AFTER:
                state["phase"] = config.CURRICULUM_PHASE_FULL_RACE
                state["target"] = None
            else:
                state["target"] = candidate
            return state, {
                "type": "advance",
                "completed_target": previous,
                "next_target": state["target"],
                "phase": state["phase"],
                "streak": streak,
            }
        # Already in the final phase: keep counting without a new target.
        return state, {"type": "full_race_streak", "streak": streak}

    state["successes"] = 0
    state["failures"] += 1
    if (
        state["phase"] == config.CURRICULUM_PHASE_CHECKPOINT
        and state["failures"] >= config.CURRICULUM_ROLLBACK_FAILURES
    ):
        previous = state["target"]
        if previous is not None and int(previous) > state["floor"]:
            state["target"] = max(
                state["floor"],
                int(previous) - config.CURRICULUM_CP_INCREMENT,
            )
            state["failures"] = 0
            return state, {
                "type": "rollback",
                "old_target": previous,
                "new_target": state["target"],
                "phase": state["phase"],
            }
    return state, {"type": "failure", "failures": state["failures"]}


def to_extra(state):
    """Metadata fields written into a checkpoint."""
    return {
        "curriculum_phase": state["phase"],
        "target_progress": state["target"],
        "target_cp": state["target"],
        "curriculum_floor": state["floor"],
        "curriculum_successes": state["successes"],
        "curriculum_failures": state["failures"],
    }


def apply_to_env(state, env):
    """Push the numeric target (or its absence) onto an environment."""
    target = state["target"]
    env.target_progress = target
    env.target_cp = target
    return target
