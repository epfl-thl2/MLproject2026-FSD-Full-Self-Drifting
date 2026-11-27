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
ACTION_DURATIONS = (1, 2, 3)
ACTION_DURATION_FORMULAS = {
    "accelerate": (0.5, 0.15),
    "turn_left": (0.3, 0.10),
    "turn_right": (0.3, 0.10),
    "reverse": (0.5, 0.15),
    "drift_left": (0.3, 0.10),
    "drift_right": (0.3, 0.10),
}
# Retained for checkpoint compatibility; no duration multiplier is used now.
ACTION_DURATION_MULTIPLIERS = {}
# Weighted exploration while epsilon is active. Each action group's weight
# is divided equally across its three duration bins.
EXPLORATION_ACTION_WEIGHTS = {
    "accelerate": 0.50,
    "turn_left": 0.10,
    "turn_right": 0.10,
    "drift_left": 0.10,
    "drift_right": 0.10,
    "reverse": 0.10,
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
SAFE_TERRAINS = (2, 7)
EXTRA_SAFE_TERRAINS = {4: (3,), 22: (3,), 56: (3,), 30: (4,), 11: (4,), 20: (5,)}
STUCK_SPEED_THRESHOLD = 50
SPEED_SCALE = 1200.0  # A normalization scale, not km/h.
MAX_EPISODE_SECONDS = 180.0
STUCK_SECONDS = 15.0

# New weights inspired by Reference; NOT a reproduction of its reward scale.
REWARD_MODE = "reference"
REFERENCE_REWARD = {
    "wall": 0.0,
    "terrain": -15.0,
    "time": -1.0,
    "time_fast": -0.5,
    "backwards": -2.0,
    "backwards_interval": 10,
    "terrain_interval": 50,
    "time_interval": 50,
    "wall_speed_max": 600.0,
    "wall_hits_to_stop": 7,
    "wall_reset_frames": 800,
    "checkpoint_numerator": 8700.0,
    "max_game_time": 18000,
}
LAP_REWARD_INCREMENT = 0.25
REWARD_WEIGHTS = {
    "progress": 1.0,       # Per newly reached checkpoint index.
    "start": 2.0,          # Cross from pre-start into lap 0, cp 0.
    "backtrack": -1.0,     # Per checkpoint-progress unit lost.
    "lap": 5.0,            # Base reward per new completed lap.
    "coin": 0.1,           # Per positive coin count increase.
    "finish": 25.0,        # Once per race.
    "wall": 0.0,           # Collision reward penalty disabled.
    "terrain": -0.25,      # Per second on unsafe terrain.
    "backwards": -25.0,    # Per second facing backwards (10x previous penalty).
    "time": -0.25,         # Per second of active racing (5x previous penalty).
    "speed": 0.02,         # Positive forward-speed reward per second.
    "low_speed": -0.2,     # Squared normalized speed deficit.
    "repeat_action": -0.2,  # Repeated same-direction steering/drift.
    "no_progress": -10.0,   # Per no-checkpoint timeout interval.
    "stuck": -2.0,         # Once when stopping a stuck episode.
}
SPEED_REWARD_HEADING = 8  # Only heading flag 8 receives speed reward.
SPEED_REWARD_MIN = 300.0  # Minimum positive speed for the reward.
SPEED_NON_HEADING_PENALTY = 2.5
LOW_SPEED_TARGET = 300.0
NO_PROGRESS_SECONDS = 20.0

# Set only after checking raw fields, lap transitions and finish on this ROM.
TELEMETRY_VERIFIED = False
