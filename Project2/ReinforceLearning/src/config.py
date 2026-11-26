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
MGBA_STATE_PATH = CHECKPOINT_DIR / "mgba_start.state"
MGBA_STATE_META_PATH = CHECKPOINT_DIR / "mgba_start.json"
SCREENSHOT_PATH = REINF_DIR / "tmp" / "mgba_frame.png"

TRACK_NAME = "Peach Circuit"  # Record the track you select manually.
CHARACTER_NAME = "Mario"
MODE = "Race"
TOTAL_LAPS = 3

# These are nominal timings at normal emulator speed, not frame-locked input.
FPS = 59.7275
ACTION_FRAMES = 4
# The native PNG screenshot path adds I/O overhead between actions. Hold the
# key longer during initial testing; revisit this after capture optimization.
ACTION_SECONDS = 0.2
HOST = "127.0.0.1"
PORT = 8765
CONNECT_TIMEOUT = 120.0
READ_TIMEOUT = 3.0
# Manual calibration rate: 0.5 Hz. This is not the future RL control rate.
TEST_INTERVAL = 2.0
TEST_SECONDS = 60.0

# Frame observation settings for DQN. The thesis uses 100x100 grayscale frames
# with one action every four game frames.
FRAME_SIZE = (100, 100)
FRAME_SKIP = 4
CAPTURE_WINDOW_TITLE = ("mGBA", "Mario Kart")

# GBA button names accepted by automatic.press_buttons; A means keyboard X.
# This is a future training action set, NOT enviroment.RACE_ACTIONS indices.
ACTIONS = {
    "coast": (),
    "accelerate": ("a",),
    "accelerate_left": ("a", "left"),
    "accelerate_right": ("a", "right"),
    "brake": ("b",),
    "drift_left": ("a", "r", "left"),
    "drift_right": ("a", "r", "right"),
}

# Initial small-network settings; no training runs when this file is imported.
TRAINING = {
    "algorithm": "DQN",
    "seed": 2026,
    "hidden_sizes": (64, 64),
    "learning_rate": 0.0003,
    "gamma": 0.99,
    "batch_size": 64,
    "buffer_size": 50000,
    "learning_starts": 2000,
    "train_freq": 4,
    "target_update_interval": 1000,
    "total_timesteps": 100000,
    "exploration_fraction": 0.3,
    "exploration_final_eps": 0.05,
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
    "speed": (0x03003C56, "|u2"),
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
BACKWARDS_THRESHOLD = 15
SAFE_TERRAINS = (2, 7)
EXTRA_SAFE_TERRAINS = {4: (3,), 22: (3,), 56: (3,), 30: (4,), 11: (4,), 20: (5,)}
WALL_SPEED_THRESHOLD = 600
STUCK_SPEED_THRESHOLD = 50
SPEED_SCALE = 1200.0  # A normalization scale, not km/h.
MAX_EPISODE_SECONDS = 180.0
STUCK_SECONDS = 15.0

# New weights inspired by Reference; NOT a reproduction of its reward scale.
REWARD_WEIGHTS = {
    "progress": 1.0,       # Per newly reached checkpoint index.
    "lap": 5.0,            # Once per new completed lap.
    "finish": 25.0,        # Once per race.
    "wall": -1.0,          # On a new collision flag.
    "terrain": -0.25,      # Per second on unsafe terrain.
    "backwards": -0.5,     # Per second facing backwards.
    "time": -0.05,         # Per second of active racing.
    "stuck": -2.0,         # Once when stopping a stuck episode.
}

# Set only after checking raw fields, lap transitions and finish on this ROM.
TELEMETRY_VERIFIED = False
