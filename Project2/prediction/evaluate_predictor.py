"""Frozen-policy evaluation specified by PreMetrics.md."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from Project2.prediction.src.predictor_evaluation import main

if __name__ == "__main__":
    raise SystemExit(main())
