"""Verify an archive or replay its original inputs in mGBA with frame comparisons."""

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from Project2.prediction.src.lap_replay import main

if __name__ == "__main__":
    raise SystemExit(main())
