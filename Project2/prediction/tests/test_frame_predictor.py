"""Prediction-specific contracts: actions, training, provenance and metrics."""
from pathlib import Path
import tempfile
import unittest

import numpy as np
import torch

from Project2.prediction.src.frame_predictor import (
    BUTTON_BITS, MODEL_VERSION, FramePredictor, encode_mask, load_predictor, predict_1s,
)
from Project2.prediction.src.predictor_training import image_metrics, load_pairs, write_json
from Project2.SupervisedLearning.src import common


def collection(root, race="race01", split="train", state_hash="state1", offset=0, mask=1):
    root.mkdir()
    manifest = {"horizon": 60, "fps": 59.7275, "image_shape": [160, 240],
                "button_bits": common.KEY_BITS, "actions": [mask], "dataset_version": "test_v1",
                "anchors": [{"anchor_id": "anchor1", "parent_race_id": race,
                             "split": split, "state_sha256": state_hash}], "race_splits": {race: split}}
    write_json(root / "manifest.json", manifest)
    write_json(root / "report.json", {"structural_checks_passed": True, "rejected": 0,
                                      "failure": None, "training_ready": False})
    rows = []
    for repeat in (False, True):
        branch = "mask_1_repeat" if repeat else "mask_1"
        row = {"anchor_id": "anchor1", "branch_id": branch, "parent_race_id": race,
               "split": split, "is_repeat": repeat, "reasons": [], "path": branch + ".npz"}
        np.savez(root / row["path"], **{k: v for k, v in row.items() if k not in ("reasons", "path")},
                 effective_mask=mask, requested_mask=mask, horizon=60, held_updates=60,
                 frame_t=100, frame_target=160, dataset_version="test_v1", fps=59.7275,
                 image_t=np.full((160, 240), offset, np.uint8),
                 image_target=np.full((160, 240), 120, np.uint8))
        rows.append(row)
    write_json(root / "index.json", rows)


class PredictorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(2)

    def test_action_encoding_and_rejections(self):
        self.assertEqual(encode_mask(1).sum(), 1)
        self.assertEqual(encode_mask(33).sum(), 2)
        for mask in (-1, 4, 512, 16 + 32, 64 + 128):
            with self.assertRaises(ValueError):
                encode_mask(mask)

    def test_training_roundtrip_and_inference_coverage(self):
        torch.manual_seed(2026)
        model = FramePredictor(width=2)
        x = torch.rand(1, 1, 160, 240)
        a = torch.from_numpy(encode_mask(1))[None]
        optimizer = torch.optim.Adam(model.parameters(), lr=0.001)
        pred = model(x, a)
        self.assertEqual(tuple(pred.shape), tuple(x.shape))
        self.assertTrue(bool(((pred >= 0) & (pred <= 1)).all()))
        loss = (pred - 0.25).abs().mean()
        loss.backward()
        self.assertTrue(any(p.grad is not None and p.grad.abs().sum() > 0 for p in model.action.parameters()))
        before = model.output.weight.detach().clone()
        optimizer.step()
        self.assertFalse(torch.equal(before, model.output.weight))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "checkpoint.pt"
            torch.save({"model_version": MODEL_VERSION, "width": 2, "button_bits": BUTTON_BITS,
                        "image_shape": [160, 240], "horizon": 60, "supported_masks": [1],
                        "state_dict": model.state_dict()}, path)
            loaded, metadata = load_predictor(path)
            self.assertTrue(torch.equal(model(x, a), loaded(x, a)))
            self.assertEqual(predict_1s(loaded, metadata, np.zeros((160, 240), np.uint8), 1).shape, (160, 240))
            with self.assertRaisesRegex(ValueError, "coverage"):
                predict_1s(loaded, metadata, np.zeros((160, 240), np.uint8), 33)

    def test_metrics_known_images(self):
        x, y = torch.zeros(2, 1, 160, 240), torch.ones(2, 1, 160, 240)
        metrics = image_metrics(x, y)
        self.assertTrue(torch.allclose(metrics["mae_255"], torch.tensor([255., 255.])))
        self.assertTrue(torch.allclose(metrics["gameplay_mae_255"], metrics["mae_255"]))
        expected = 0.01 ** 2 / (1 + 0.01 ** 2)
        self.assertTrue(torch.allclose(metrics["ssim"], torch.full((2,), expected), atol=1e-7))
        same = image_metrics(x, x)
        self.assertTrue(torch.equal(same["mae_255"], torch.zeros(2)))
        self.assertTrue(torch.equal(same["ssim"], torch.ones(2)))

    def test_repeat_exclusion_and_explicit_fit_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "collection"
            collection(root)
            with self.assertRaisesRegex(ValueError, "fit-only"):
                load_pairs([root])
            rows, provenance = load_pairs([root], fit_only=True)
            self.assertEqual(len(rows), 1)
            self.assertEqual(provenance["excluded_repeats"], 1)

    def test_cross_race_split_leakage_and_duplicate_branches_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            first, second = Path(tmp) / "first", Path(tmp) / "second"
            collection(first)
            collection(second, split="val", state_hash="state2", offset=1)
            with self.assertRaisesRegex(ValueError, "Race leakage"):
                load_pairs([first, second], fit_only=True)
            with self.assertRaisesRegex(ValueError, "Duplicate source"):
                load_pairs([first, first], fit_only=True)

    def test_incorrect_frame_target_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "collection"
            collection(root)
            path = root / "mask_1.npz"
            with np.load(path) as data:
                payload = dict(data)
            payload["frame_target"] = 159
            np.savez(path, **payload)
            with self.assertRaisesRegex(ValueError, "action/frame interval"):
                load_pairs([root], fit_only=True)

    def test_same_source_state_different_actions_cannot_cross_splits(self):
        with tempfile.TemporaryDirectory() as tmp:
            first, second = Path(tmp) / "first", Path(tmp) / "second"
            collection(first)
            collection(second, race="race02", split="val", mask=33, offset=1)
            with self.assertRaisesRegex(ValueError, "Source state leakage"):
                load_pairs([first, second], fit_only=True)


if __name__ == "__main__":
    unittest.main()
