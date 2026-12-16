"""Exercise the archive and a tiny synthetic fine-tune without a game or original runs."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "SupervisedLearning"))
import stage4
from src import common, model


class CombinedTest(unittest.TestCase):
    def test_archived_models(self):
        with mock.patch.object(sys, "argv", ["stage4.py"]):
            self.assertEqual(stage4.main(), 0)

    def test_replay(self):
        payload = torch.load(stage4.COMBINED, map_location="cpu", weights_only=True)
        rows = stage4.inspect_split(payload)
        counts = {k: (episodes, 3 * episodes) for k, (episodes, _) in stage4.COUNTS.items()}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            out = root / "results/replay.pt"
            with mock.patch.object(stage4, "HERE", root), \
                    mock.patch.object(stage4, "REPLAY", out), \
                    mock.patch.object(stage4, "COUNTS", counts), \
                    mock.patch.object(common, "LOG_DIR", root / "log"):
                with self.assertRaisesRegex(SystemExit, "Missing 34"):
                    stage4.retrain(payload, rows)
                for _, run_id, name in rows:
                    path = root / name
                    path.parent.mkdir(exist_ok=True, parents=True)
                    frames = np.full((3, 160, 240), 100, dtype=np.uint8)
                    frames[1, :, :80] = 200
                    frames[2, :, -80:] = 200
                    np.savez(path, frames=frames, masks=[1, 17, 33], run_id=run_id)
                payload["training"]["epochs"] = 1
                self.assertEqual(stage4.retrain(payload, rows), 0)
                _, masks, fitted = model.load_checkpoint(out)
                self.assertEqual(masks, [1, 17, 33])
                for name in counts:
                    self.assertEqual(fitted["split"][name], payload["split"][name])
                self.assertEqual(Path(fitted["training"]["resumed_from"]), stage4.V8)
                before = torch.load(stage4.V8, map_location="cpu", weights_only=True)
                self.assertTrue(any(
                    not torch.equal(weight, before["model_state"][name])
                    for name, weight in fitted["model_state"].items()
                    if name.startswith("features.")
                ))
                with self.assertRaisesRegex(SystemExit, "Archive the previous replay"):
                    stage4.retrain(payload, rows)


if __name__ == "__main__":
    unittest.main()
