"""Train the action-conditioned future-frame model."""
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from Project2.prediction.src.predictor_training import main

if __name__ == "__main__":
    raise SystemExit(main())
