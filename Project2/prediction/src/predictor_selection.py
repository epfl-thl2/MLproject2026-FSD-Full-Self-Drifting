"""Frozen-policy validation only: never used by the training loss or test set."""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import torch

from Project2.SupervisedLearning.src import model as policy_model
from .predictor_losses import ROAD_ROI

MASKS = (1, 33, 17)
LABELS = ("A", "A+Left", "A+Right")
DEFAULT_POLICY = Path(__file__).resolve().parents[2] / "SupervisedLearning/checkpoints/bc_model_v8.pt"


def policy_metrics(truth, estimated):
    truth, estimated = np.asarray(truth), np.asarray(estimated)
    if truth.shape != estimated.shape or truth.ndim != 1:
        raise ValueError("Expected paired one-dimensional policy actions")
    if not set(truth.tolist() + estimated.tolist()).issubset(MASKS):
        raise ValueError("Unexpected policy action")
    matrix = [[int(((truth == a) & (estimated == b)).sum()) for b in MASKS] for a in MASKS]
    result = {"n": len(truth), "correct": int((truth == estimated).sum()),
              "agreement": float((truth == estimated).mean()) if len(truth) else None,
              "confusion": matrix, "by_target_action": {}}
    for mask, label in zip(MASKS, LABELS):
        subset = truth == mask
        n, correct = int(subset.sum()), int(((truth == estimated) & subset).sum())
        result["by_target_action"][label] = dict(n=n, correct=correct, agreement=correct / n if n else None)
    turning = truth != 1
    result.update(turn_n=int(turning.sum()),
                  missed_turns=int((turning & (estimated == 1)).sum()),
                  opposite_turns=int((turning & (estimated != 1) & (estimated != truth)).sum()))
    return result


def selection_summary(truth, predicted, copied, road_errors, races):
    """Pooled left/right macro recall; per-race results retain absent classes as null.

    Eligibility means neither turn direction regresses from copying. It is not
    an acceptance claim. Equal scores keep the earlier epoch/registered recipe.
    """
    truth, predicted, copied = map(np.asarray, (truth, predicted, copied))
    errors, races = np.asarray(road_errors, dtype=float), np.asarray(races)
    if errors.shape != truth.shape or races.shape != truth.shape or not np.isfinite(errors).all():
        raise ValueError("Expected finite per-sample road errors and paired race identities")

    def one(indices):
        p, b = policy_metrics(truth[indices], predicted[indices]), policy_metrics(truth[indices], copied[indices])
        left, right = [p['by_target_action'][label]['agreement'] for label in LABELS[1:]]
        present = left is not None and right is not None
        return dict(n=p['n'], predictor=p, copy_current=b,
                    balanced_turn_agreement=(left + right) / 2 if present else None,
                    missed_turn_rate=p['missed_turns'] / p['turn_n'] if p['turn_n'] else None,
                    road_mae_255=float(errors[indices].mean()) if p['n'] else None,
                    eligible=present and all(p['by_target_action'][label]['agreement'] >=
                                             b['by_target_action'][label]['agreement'] for label in LABELS[1:]))

    result = one(np.ones(len(truth), dtype=bool))
    result['per_race'] = {str(race): one(races == race) for race in sorted(set(races.tolist()))}
    result['missing_turn_classes'] = [label for label in LABELS[1:]
                                      if result['predictor']['by_target_action'][label]['n'] == 0]
    return result


def selection_rank(summary):
    """Larger is better, including both tie breakers. Missing classes fail closed."""
    values = [summary[k] for k in ('balanced_turn_agreement', 'missed_turn_rate', 'road_mae_255')]
    if any(v is None for v in values) or not np.isfinite(values).all():
        raise ValueError("Validation requires both left and right turn samples")
    return (values[0], -values[1], -values[2])


class TurnValidator:
    def __init__(self, rows, checkpoint=DEFAULT_POLICY, device='cpu', batch_size=8):
        if not rows or any(r['split'] != 'val' for r in rows):
            raise ValueError('Turn selection accepts validation rows only')
        if any(r['mask'] != 1 for r in rows):
            raise ValueError('Round-one turn selection requires A-only pairs')
        self.rows, self.batch_size = rows, batch_size
        self.checkpoint = Path(checkpoint).resolve()
        digest_before = hashlib.sha256(self.checkpoint.read_bytes()).hexdigest()
        self.policy, masks, payload = policy_model.load_checkpoint(self.checkpoint, device)
        if set(masks) != set(MASKS) or payload.get('normalization') != 'uint8_div_255':
            raise ValueError('Expected frozen three-action v8 with uint8_div_255')
        self.masks = np.asarray(masks)
        self.policy.eval().requires_grad_(False)
        self.provenance = dict(path=str(self.checkpoint), sha256=digest_before,
                               class_masks=list(map(int, masks)), used_in_loss=False)
        self.truth = self.actions(np.stack([r['y'] for r in rows]))
        self.copied = self.actions(np.stack([r['x'] for r in rows]))
        self.races = [r['parent_race_id'] for r in rows]
        baseline = selection_summary(self.truth, self.copied, self.copied,
                                     np.zeros(len(rows)), self.races)
        selection_rank(baseline)  # Fail before training, never replace a missing class with zero.
        self.verify_policy()

    @torch.inference_mode()
    def actions(self, images):
        chunks = []
        for start in range(0, len(images), self.batch_size):
            logits = policy_model.logits_on_frames(self.policy, images[start:start + self.batch_size])
            chunks.append(self.masks[logits.argmax(1).cpu().numpy()])
        return np.concatenate(chunks)

    def score(self, predictions):
        predictions = np.asarray(predictions)
        if predictions.shape != (len(self.rows), 160, 240) or not np.isfinite(predictions).all():
            raise ValueError('Invalid normalized validation predictions')
        if np.any(predictions < 0) or np.any(predictions > 1):
            raise ValueError('Validation predictions must be in [0,1]')
        frames = np.clip(np.rint(predictions * 255), 0, 255).astype(np.uint8)
        y0, y1, x0, x1 = ROAD_ROI
        target = np.stack([r['y'] for r in self.rows])
        errors = np.abs(frames[:, y0:y1, x0:x1].astype(np.float32) - target[:, y0:y1, x0:x1]).mean((1, 2))
        return selection_summary(self.truth, self.actions(frames), self.copied, errors, self.races)

    def verify_policy(self):
        if hashlib.sha256(self.checkpoint.read_bytes()).hexdigest() != self.provenance['sha256']:
            raise ValueError('Frozen policy checkpoint changed during validation')
