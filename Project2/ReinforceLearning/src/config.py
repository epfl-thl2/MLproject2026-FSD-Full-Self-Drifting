"""Settings for one manually selected race/trial car and track.

Memory addresses and race codes come from Reference, not live calibration.
The public menu number is NOT the track ID stored in game memory.
"""

from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent
REINF_DIR = SRC_DIR.parent
PROJECT_DIR = SRC_DIR.parents[1]
REFERENCE_DIR = PROJECT_DIR / "Reference" / "MarioKartSuperCircuit-GbAdvance"
LUA_PATH = SRC_DIR / "state_reader.lua"
LOG_DIR = REINF_DIR / "log"
CHECKPOINT_DIR = REINF_DIR / "checkpoints"
PPO_CHECKPOINT_DIR = CHECKPOINT_DIR / "ppo"
MGBA_STATE_PATH = CHECKPOINT_DIR / "mgba_start.state"
MGBA_STATE_META_PATH = CHECKPOINT_DIR / "mgba_start.json"
SCREENSHOT_PATH = REINF_DIR / "tmp" / "mgba_frame.png"

TRACK_NAME = "Peach Circuit"  # Record the track you select manually.
CHARACTER_NAME = "Mario"
MODE = "Race"
TOTAL_LAPS = 3

# These are nominal timings at normal emulator speed, not frame-locked input.
FPS = 59.7275
CONTROL_HZ = 4.0
CONTROL_SECONDS = 1.0 / CONTROL_HZ
# Default/manual action duration; the policy selects one of three duration levels.
ACTION_FRAMES = round(CONTROL_SECONDS * 60)
ACTION_SECONDS = CONTROL_SECONDS
# Duration levels are 1/2/3. The actual seconds depend on the action.
# accelerate/reverse: 0.5 + level * 0.15 -> 0.65/0.80/0.95 s
# turn and drift:     0.3 + level * 0.10 -> 0.40/0.50/0.60 s
# Only level 2 is exposed for turn/drift, so their control duration is 0.50 s.
ACTION_DURATIONS = (1, 2, 3)
STEERING_ACTIONS = (
    "turn_left",
    "turn_right",
    "reverse_left_turn",
    "reverse_right_turn",
    "drift_left",
    "drift_right",
)
FIXED_STEERING_DURATION_LEVEL = 2
ENABLED_ACTIONS = (
    "accelerate",
    "turn_left",
    "turn_right",
    "reverse_left_turn",
    "reverse_right_turn",
)
REVERSE_TURN_ACTIONS = (
    "reverse_left_turn",
    "reverse_right_turn",
)
FIXED_ACTION_DURATION_LEVELS = {
    "accelerate": 2,
    "turn_left": 2,
    "turn_right": 2,
    "reverse_left_turn": 2,
    "reverse_right_turn": 2,
}
FIXED_ACTION_DURATIONS = {
    "accelerate": 0.8,
    # Turns were 0.6 s. A 0.6 s steering hold turned the car past the corner and
    # straight into the wrong-way check, so every steering decision in the
    # 500-step run ended in a -100 termination. Halved so one decision is a
    # correction rather than a full corner entry.
    "turn_left": 0.3,
    "turn_right": 0.3,
    "reverse_left_turn": 0.3,
    "reverse_right_turn": 0.3,
}
# A single accelerate decision that immediately follows an executed turn is
# shortened. Holding 0.8 s of throttle straight out of a corner overshoots the
# exit, so the first throttle after any of the four turns lasts 0.2 s.
POST_TURN_ACCEL_SECONDS = 0.2
TURN_ACTIONS = (
    "turn_left",
    "turn_right",
    "reverse_left_turn",
    "reverse_right_turn",
)
# Bumped whenever the action-duration rule changes meaning, so a checkpoint
# trained under the old rule cannot be resumed or scored as if it were current.
ACTION_DURATION_RULE_VERSION = 3


def resolve_action_duration(action, previous_action=None):
    """Return the seconds an executed action should be held.

    The only context-sensitive case is a plain ``accelerate`` directly after an
    executed turn. ``previous_action`` must be the last action the environment
    actually executed, not the last one the policy requested, and it must be
    cleared on reset so the first throttle of a new episode is a full 0.8 s.
    """
    if action == "accelerate" and previous_action in TURN_ACTIONS:
        return POST_TURN_ACCEL_SECONDS
    return FIXED_ACTION_DURATIONS[action]


def action_frames(duration):
    """Convert seconds to integer emulator frames at the project frame rate."""
    return max(1, round(float(duration) * FPS))
MAX_CONSECUTIVE_STEERING = 3
MAX_ACTION_PROBABILITY = 0.60
MIN_ACTION_PROBABILITY = 0.10
# Uniform action mixing is exploration noise layered on the learned policy.
# 0.50 meant that even a confident left turn executed only 60% of the time and
# the two reverse actions together kept at least 20% of the mass, which makes a
# racing line impossible to hold. The mix is annealed instead.
POLICY_EXPLORATION_MIX = 0.02
POLICY_EXPLORATION_MIX_START = 0.10
POLICY_EXPLORATION_MIX_END = POLICY_EXPLORATION_MIX
POLICY_EXPLORATION_ANNEAL_STEPS = 10000


def exploration_mix(steps_done=0):
    """Uniform-mixing weight for a given sampler step.

    A rollout must use one fixed value for both sampling and the update that
    follows it, otherwise the recomputed log probabilities no longer match the
    stored ones and the PPO ratio stops being 1 at the first epoch. Callers
    freeze the result once per rollout.
    """
    start = float(POLICY_EXPLORATION_MIX_START)
    end = float(POLICY_EXPLORATION_MIX_END)
    anneal = max(1, int(POLICY_EXPLORATION_ANNEAL_STEPS))
    progress = min(1.0, max(0.0, float(steps_done)) / anneal)
    if progress <= 0.0:
        return start
    if progress >= 1.0:
        return end
    return start + (end - start) * progress


ACTION_DURATION_FORMULAS = {
    "accelerate": (0.5, 0.15),
    "turn_left": (0.3, 0.10),
    "turn_right": (0.3, 0.10),
    "reverse": (0.5, 0.15),
    "reverse_left_turn": (0.3, 0.10),
    "reverse_right_turn": (0.3, 0.10),
    "drift_left": (0.3, 0.10),
    "drift_right": (0.3, 0.10),
    "disabled": (0.0, 0.0),
}
# Retained for checkpoint compatibility; no duration multiplier is used now.
ACTION_DURATION_MULTIPLIERS = {}
# Weighted exploration while epsilon is active. Each action group's weight
# is divided equally across its three duration bins.
EXPLORATION_ACTION_WEIGHTS = {
    "accelerate": 0.40,
    "turn_left": 0.15,
    "turn_right": 0.15,
    "reverse_left_turn": 0.15,
    "reverse_right_turn": 0.15,
}
HOST = "127.0.0.1"
PORT = 8765
CONNECT_TIMEOUT = 120.0
READ_TIMEOUT = 3.0
# Manual calibration rate: 0.5 Hz. This is not the future RL control rate.
TEST_INTERVAL = 2.0
TEST_SECONDS = 60.0

# FRAME_SIZE is passed to image resizing as (width, height).
# OBSERVATION_SHAPE is the array shape used by the CNN/replay buffer (height, width).
FRAME_SIZE = (240, 160)
OBSERVATION_SHAPE = (160, 240)
# A single grayscale frame cannot tell the network how fast the kart is moving
# or how far around the course it is, so a small scalar vector is fed alongside
# the image. Without it the policy saw an identical picture at rest and at full
# speed, which is why 500-step runs drove at 800 into the wrong way.
OBSERVATION_FEATURE_NAMES = (
    "speed",          # signed speed / SPEED_NORM
    "heading",        # isGoingBackwards / 24
    "progress",       # gate progress / MAX_RACE_PROGRESS
    "lap",            # lap / TOTAL_LAPS
    "time",           # in-game timer / TIME_NORM
    "no_progress",    # stalled seconds / no_progress_seconds
)
OBSERVATION_FEATURE_DIM = len(OBSERVATION_FEATURE_NAMES)
SPEED_NORM = 1200.0
TIME_NORM = 18000.0
# Peach Circuit reports 29 gates per lap, so a full race is 3 x 29 = 87.
MAX_RACE_PROGRESS = TOTAL_LAPS * 29
FRAME_SKIP = ACTION_FRAMES
CAPTURE_WINDOW_TITLE = ("mGBA", "Mario Kart")

# GBA button names accepted by automatic.press_buttons; A means keyboard X.
# These are manual-control presets, NOT the current DQN action table.
ACTIONS = {
    "coast": (),
    "accelerate": ("a",),
    "accelerate_left": ("a", "left"),
    "accelerate_right": ("a", "right"),
    "brake": ("b",),
    "drift_left": ("a", "r", "left"),
    "drift_right": ("a", "r", "right"),
}

# Training milestones are cumulative: 1000, 2000, 3000, ... transitions.
# Initial small-network settings; no training runs when this file is imported.
TRAINING = {
    "algorithm": "DQN",
    "seed": 2026,
    "features_dim": 512,
    "learning_rate": 0.0003,
    "gamma": 0.99,
    "batch_size": 16,
    # Native 240x160 frames are memory-heavy because replay stores s and s'.
    "buffer_size": 3000,
    "learning_starts": 200,
    "train_freq": 4,
    "target_update_interval": 100,
    "total_timesteps": 1000,
    "exploration_fraction": 0.8,
    "epsilon_start_first": 1.0,
    "epsilon_start_resume": 0.6,
    "exploration_final_eps": 0.2,
    "checkpoint_interval": 500,
    "log_interval": 1,
    "device": "auto",
}

# PPO uses on-policy rollouts, so it does not reuse the DQN replay buffer.
PPO_TRAINING = {
    "seed": 2026,
    "features_dim": 512,
    "learning_rate": 0.0001,
    "gamma": 0.99,
    "gae_lambda": 0.95,
    "clip_ratio": 0.2,
    "value_coef": 0.5,
    "entropy_coef": 0.03,
    "reward_scale": 0.1,
    "epochs": 4,
    "batch_size": 32,
    "rollout_steps": 128,
    "max_grad_norm": 0.5,
    "total_timesteps": 1000,
    "checkpoint_interval": 500,
    "log_interval": 1,
    "device": "auto",
}

# name: (GBA bus address, Gym Retro data type). No addresses are PC pointers.
# d = packed BCD; n = low-nibble BCD; >< = mixed-endian, not little-endian.
# VRAM/OAM fields can depend on displayed graphics; verify them in test2.py.
# lap is zero-based: 0/1/2 are the three race laps and 3 means finished.
# place is zero-based: 0 is first and 7 is eighth/last.
# terrainType depends on courseType; value 7 also marks jump/brake/drift.
MEMORY_FIELDS = {
    "boosting": (0x020326C9, ">d8"),
    "coins": (0x03003D10, "<u2"),
    "courseType": (0x06010A7C, "|d1"),
    "cp": (0x030023CC, "|u1"),
    "cp_change": (0x030023D0, "|u1"),
    "hit": (0x03003570, "|u1"),
    "isGoingBackwards": (0x03003C3D, ">u1"),
    "itemSlot": (0x06000E62, "|u1"),
    "lakituOnScreen": (0x0202ACF5, "><u4"),
    "lap": (0x03003C5D, "><n4"),
    "place": (0x030023B4, "=u4"),
    "race_state": (0x0700000D, "|u1"),
    # Reverse speed is stored as a signed 16-bit value.
    "speed": (0x03003C56, "|i2"),
    "terrainType": (0x03003BEC, "<u2"),
    "time": (0x03005C80, "|u2"),
    "track": (0x02004B66, "|u1"),
    "turbo": (0x02032899, ">n8"),
}

# Candidate checkpoint spans: Reference's getLapsize() returns size + 1.
# ID 44 has conflicting entries (16 and 36); omit it instead of guessing.
CHECKPOINT_SPANS = {
    35: 29, 11: 13, 23: 49, 73: 29, 63: 41, 27: 29,
    37: 37, 26: 45, 70: 41, 69: 37, 4: 41, 36: 53,
    12: 41, 51: 49,
}
CHECKPOINT_SPAN_OVERRIDE = None
ACTIVE_RACE_STATES = (115, 113, 81)
# 117 ends a Time Trial; 4 ends a race against opponents and also appears when
# a manually paused game is inspected. Training actions never pause the game.
FINISH_RACE_STATES = (117, 4)
ABORT_RACE_STATES = ()
# Reference classification: 0/8 are normal; 16/24 are wrong-way.
BACKWARDS_THRESHOLD = 15
# --- Backwards termination -------------------------------------------------
# ``isGoingBackwards`` is 0/8 when facing the course and 16/24 when wrong-way,
# so "backwards" means a value above BACKWARDS_THRESHOLD. Terminating on it
# makes a wrong-way turn a fatal mistake instead of a free way to dodge the
# per-second penalty.
#   GRACE = 1 : terminate on the first wrong-way reading (strictest)
#   GRACE = N : allow N consecutive wrong-way decisions, so a reverse-turn
#               recovery action can still complete a three-point turn
# NOTE: with GRACE = 1 the two reverse-turn actions are effectively suicidal,
# because they only ever execute while the car is facing backwards.
# That note no longer applies: the grace below is 3.
TERMINATE_ON_BACKWARDS = True
# Consecutive wrong-way decisions before the episode is cut.
#
# This was 1, then 3. The traces show why 3 was still too tight: 13 of 16
# wrong-way terminations were preceded by a collision within three steps, at
# 80-400 speed. After a collision the kart spins, and steering it back onto the
# course needs more than three decisions, so the episode was ending before the
# recovery could finish. Ten consecutive decisions (roughly 3-6 s) is a real
# wrong-way run rather than an interrupted recovery.
BACKWARDS_TERMINATION_GRACE = 10
# Terminating is not an escape hatch: a wrong-way heading is the single worst
# outcome, worse than any amount of ordinary driving. This is the only negative
# value large enough to dominate the gate bonuses, and it is applied once, on
# the terminal step.
BACKWARDS_TERMINATION_PENALTY = -100.0

# --- Positive reward offset ------------------------------------------------
# Every decision reward gets this constant added. Set to 0: a step that makes
# no race progress must score 0, otherwise a car parked on the grass at cp=0
# collects reward forever without ever reaching a gate. The 500-step baseline
# showed exactly that (65 steps at cp=0 totalling +187).
REWARD_STEP_OFFSET = 0.0
SAFE_TERRAINS = (2, 7)
EXTRA_SAFE_TERRAINS = {4: (3,), 22: (3,), 56: (3,), 30: (4,), 11: (4,), 20: (5,)}
STUCK_SPEED_THRESHOLD = 50
SPEED_SCALE = 1200.0  # A normalization scale, not km/h.
MAX_EPISODE_SECONDS = 180.0
STUCK_SECONDS = 15.0

# New weights inspired by Reference; NOT a reproduction of its reward scale.
REWARD_MODE = "reference"
REFERENCE_REWARD = {
    # Every entry here is non-negative. A negative component lets a short
    # episode beat a long one: if the agent cannot reach the next gate, ending
    # the race by turning around costs less than continuing to accumulate
    # penalties. So a "penalty" is expressed as the ABSENCE of reward instead
    # of a subtraction, and the ordering between good and bad driving comes
    # from the positive bonuses (gate, lap, finish) that only good driving
    # collects.
    #
    # These four are kept at 0.0 because the discriminator is now the positive
    # counterpart below: a step that hits a wall is charged directly, and a
    # clean lap still out-earns a messy one.
    # Collisions were 0, which removed every gradient against wall contact; the
    # traces then showed 13 of 16 wrong-way terminations were preceded by a
    # collision within three steps, at 80-400 speed. A collision now costs 5.
    # That is far below the -100 wrong-way penalty, so a spin that also ends up
    # facing backwards still scores worse, and it does not end the episode.
    "wall": -5.0,
    "terrain": 0.0,
    "time": -0.01,
    "time_fast": -0.005,
    "backwards": 0.0,
    # Awarded on a decision with no wall hit, safe terrain, correct heading and
    # non-negative speed. Kept at 0: it is true while crawling at cp=0, so it
    # would pay for not racing. Wall avoidance is handled by the wall penalty
    # above instead.
    "clean_step": 0.0,
    # Simulated seconds without a new highest gate before the episode is cut.
    # Measured from frame deltas, not decision counts: a post-turn throttle is
    # 0.2 s and a straight one 0.8 s, so counting decisions would be uneven.
    "no_progress_seconds": 20.0,
    # Paid once per episode when a pre-start reading turns into a valid
    # lap=0, cp=0 reading, i.e. the car has actually crossed the start line.
    # Without it the first thing the agent must learn pays nothing at all: the
    # gate bonus only starts at cp=4, so there is no gradient until then.
    # Smaller than one gate (800) so it cannot be farmed by re-crossing.
    "start": 200.0,
    "backwards_interval": 10,
    "terrain_interval": 50,
    "time_interval": 50,
    "wall_speed_max": 600.0,
    "wall_hits_to_stop": 7,
    "wall_reset_frames": 800,
    "checkpoint_numerator": 17400.0,
    "max_game_time": 18000,
    # Per-gate credit already sums to roughly one checkpoint_numerator per lap.
    # Completing a lap and finishing the race must outweigh staying safe on an
    # already-credited stretch, so both get an explicit terminal bonus.
    # Gate / lap / finish were raised together with the switch to positive-only
    # rewards, so that a single gate still dwarfs the whole per-step clean
    # bonus of an episode (430 steps x (2.0 + 1.0) = 1290).
    "lap": 1600.0,
    "finish": 24000.0,
}
LAP_REWARD_INCREMENT = 0.25
REWARD_WEIGHTS = {
    "progress": 1.0,       # Per newly reached checkpoint index.
    "start": 2.0,          # Cross from pre-start into lap 0, cp 0.
    "backtrack": 0.0,     # Was -1.0; the custom branch is unused but must not
                           # disagree with the positive-only reward policy.
    "lap": 5.0,            # Base reward per new completed lap.
    "coin": 0.1,           # Per positive coin count increase.
    "finish": 25.0,        # Once per race.
    "wall": 0.0,           # Was -2.0. Collision penalty is now 0; a collision
                           # only forfeits REFERENCE_REWARD["clean_step"].
    "terrain": 0.0,        # Was -0.25. Same reasoning as wall.
    "backwards": 0.0,      # Was -25.0. Wrong-way is a termination, not a
                           # subtraction; see TERMINATE_ON_BACKWARDS.
    "time": 0.0,           # Was -0.25. No time penalty of any sign.
    # The speed term is disabled for the first baseline. It paid positive reward
    # for moving, which a straight-line crawler collects forever; gate and lap
    # bonuses are now the only source of reward.
    "speed": 0.0,          # Was 1.0.
    "low_speed": 0.0,      # Was -0.2.
    "repeat_action": 0.0,  # Was -0.5, and this one WAS applied in reference
                           # mode by the environment, so it was the only
                           # remaining negative on a normal step.
    "no_progress": 0.0,    # Was -10.0.
    "stuck": 0.0,          # Was -2.0.
}
SPEED_REWARD_HEADING = 8  # Only heading flag 8 receives speed reward.
SPEED_REWARD_MIN = 300.0  # Minimum positive speed for the reward.
SPEED_NON_HEADING_PENALTY = 2.5
LOW_SPEED_TARGET = 300.0
NO_PROGRESS_SECONDS = 20.0
LAUNCH_MIN_SPEED = 100.0
MAX_BACKWARDS_DECISIONS = 20
CURRICULUM_TARGET_CP = 4
CURRICULUM_CP_INCREMENT = 4
CURRICULUM_AUTO_ADVANCE = True
CURRICULUM_PROMOTION_SUCCESSES = 3
CURRICULUM_ROLLBACK_FAILURES = 3
# Paid once when the curriculum stage target is reached. This is the goal of
# the whole stage, so it is set comparable to one gate (800) rather than the
# old token 20, which the policy could not distinguish from noise.
CURRICULUM_TARGET_REWARD = 500.0
# Curriculum phases. Once the checkpoint stage is mastered up to this target,
# advancing further is pointless: the next target (88) exceeds the finish-line
# progress (87), so it can never be reached. The run instead enters the
# full-race phase, where the only success is the game's own finish signal.
CURRICULUM_PHASE_CHECKPOINT = "checkpoint"
CURRICULUM_PHASE_FULL_RACE = "full_race"
CURRICULUM_FULL_RACE_AFTER = 84
# A legacy checkpoint may store the unreachable 88 target; it maps to full-race.
CURRICULUM_LEGACY_FULL_RACE_TARGETS = (88,)

# Set only after checking raw fields, lap transitions and finish on this ROM.
TELEMETRY_VERIFIED = False
