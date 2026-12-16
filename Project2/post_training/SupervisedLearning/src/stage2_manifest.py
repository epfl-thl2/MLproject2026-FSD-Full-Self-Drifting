"""Stage 2 manifest, NPZ validator and split-sealed-test protection.

All functions are pure logic (no mGBA, no torch) so they can be unit-tested
offline.  The manifest is written as a JSON sidecar alongside each collected
NPZ; the validator checks structural integrity and split rules.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np


# ---------------------------------------------------------------------------
# Manifest
# ---------------------------------------------------------------------------

@dataclass
class CollectionManifest:
    """Metadata sidecar for a Stage 2 collected NPZ."""
    schema: str = "stage2_collection_manifest_v1"
    run_id: str = ""
    mode: str = "racing"
    attempt: int = 1
    checkpoint_path: str = ""
    checkpoint_sha256: str = ""
    class_masks: list[int] = field(default_factory=list)
    class_labels: list[str] = field(default_factory=list)
    decision_frames: int = 4
    fps: float = 59.7275
    max_steer_seconds: float = 0.3
    state_path: str = ""
    parent_race_id: str | None = None
    case_id: str | None = None
    case_split: str | None = None
    perturbation_mask: int | None = None
    perturbation_frames: int | None = None
    trigger_after_frames: int | None = None
    takeover_reason: str | None = None
    created_at: str = ""
    total_steps: int = 0
    teacher_steps: int = 0
    supervisable_steps: int = 0
    conflict_steps: int = 0
    finish: dict[str, Any] | None = None
    recovery: dict[str, Any] | None = None
    # Stage 3 human-correction metadata
    collection_id: str | None = None
    session_id: str | None = None
    episode_id: str | None = None
    correction_steps: int | None = None
    correction_frames: int | None = None
    outcome: str | None = None
    termination_reason: str | None = None
    data_source: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None and v != []}

    def write(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(path.name + ".tmp")
        temporary.write_text(
            json.dumps(self.to_dict(), ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
        temporary.replace(path)
        return path


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


# ---------------------------------------------------------------------------
# NPZ validator
# ---------------------------------------------------------------------------

@dataclass
class ValidationResult:
    valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def add_error(self, msg: str) -> None:
        self.errors.append(msg)
        self.valid = False

    def add_warning(self, msg: str) -> None:
        self.warnings.append(msg)


REQUIRED_NPZ_FIELDS = (
    "frames", "masks", "teacher_mask", "supervisable",
    "frame_numbers", "frame_ends",
    "run_id", "decision_frames", "fps",
)

# PostTraining §3 required audit-log fields
REQUIRED_AUDIT_FIELDS = (
    "sources", "pre_action_frames", "student_masks",
    "requested_masks", "executed_masks", "teacher_labels",
    "override_reasons", "audit_frame_starts", "audit_frame_ends",
    "parent_race_ids", "case_ids",
)


def validate_npz(path: str | Path, manifest: dict[str, Any] | None = None) -> ValidationResult:
    """Validate a Stage 2 NPZ for structural integrity and split rules."""
    result = ValidationResult(valid=True)
    path = Path(path)

    if not path.exists():
        result.add_error(f"File not found: {path}")
        return result

    try:
        with np.load(path, allow_pickle=False) as data:
            keys = set(data.files)
    except Exception as exc:
        result.add_error(f"Cannot load NPZ: {exc}")
        return result

    # Check required fields
    for field_name in REQUIRED_NPZ_FIELDS:
        if field_name not in keys:
            result.add_error(f"Missing required field: {field_name}")

    if not result.valid:
        return result

    with np.load(path, allow_pickle=False) as data:
        n = len(data["masks"])
        # Length consistency
        for field_name in ("frames", "teacher_mask", "supervisable",
                           "frame_numbers", "frame_ends"):
            if field_name in keys and len(data[field_name]) != n:
                result.add_error(
                    f"Length mismatch: {field_name} has {len(data[field_name])}, "
                    f"expected {n}"
                )

        # supervisable ⊆ teacher_mask
        if "supervisable" in keys and "teacher_mask" in keys:
            sup = np.asarray(data["supervisable"], dtype=np.bool_)
            tea = np.asarray(data["teacher_mask"], dtype=np.bool_)
            if np.any(sup & ~tea):
                result.add_error(
                    "supervisable=True on non-teacher steps — "
                    "only teacher steps can be supervisable"
                )

        # The full audit table intentionally has one row per executed control
        # step, while the legacy frames/masks table only contains recordable
        # supervision samples.  Validate each table against its own row count.
        missing_audit = [f for f in REQUIRED_AUDIT_FIELDS if f not in keys]
        if missing_audit:
            result.add_error(
                "Missing required audit field(s): " + ", ".join(missing_audit)
            )
        else:
            audit_n = len(data["sources"])
            for field_name in REQUIRED_AUDIT_FIELDS:
                if len(data[field_name]) != audit_n:
                    result.add_error(
                        f"Audit length mismatch: {field_name} has "
                        f"{len(data[field_name])}, expected {audit_n}"
                    )
            allowed_sources = {"model", "perturbation", "teacher"}
            unknown_sources = set(str(value) for value in data["sources"]) - allowed_sources
            if unknown_sources:
                result.add_error(
                    f"Unknown audit source(s): {sorted(unknown_sources)}"
                )
            if manifest and "total_steps" in manifest:
                if int(manifest["total_steps"]) != audit_n:
                    result.add_error(
                        f"Manifest total_steps={manifest['total_steps']} does not "
                        f"match audit rows={audit_n}"
                    )

        # Check class table consistency if manifest provided
        if manifest and "class_masks" in manifest:
            class_masks = set(int(m) for m in manifest["class_masks"])
            sup = np.asarray(data["supervisable"], dtype=np.bool_)
            masks = np.asarray(data["masks"], dtype=np.int64)
            sup_masks = masks[sup]
            for mask in np.unique(sup_masks):
                if int(mask) not in class_masks:
                    result.add_error(
                        f"Supervisable mask {int(mask)} not in class table "
                        f"{sorted(class_masks)}"
                    )

        # Check sealed-test protection
        case_id = None
        if manifest:
            case_id = manifest.get("case_id")
        elif "case_ids" in keys:
            ids = data["case_ids"]
            if ids.size > 0:
                case_id = str(ids[0])

        if case_id and "sealed" in str(case_id).lower():
            result.add_error(
                f"sealed-test case_id '{case_id}' must not enter training data"
            )

    return result


# ---------------------------------------------------------------------------
# Split protection
# ---------------------------------------------------------------------------

SEALED_SPLIT_PREFIX = "sealed"


def is_sealed_case(case_id: str | None) -> bool:
    """Return True if the case_id indicates a sealed-test case."""
    if not case_id:
        return False
    return SEALED_SPLIT_PREFIX in case_id.lower()


def assert_not_sealed(case_id: str | None) -> None:
    """Raise if the case_id belongs to a sealed-test split."""
    if is_sealed_case(case_id):
        raise ValueError(
            f"Refusing to collect training data for sealed-test case '{case_id}'. "
            "Sealed-test cases are reserved for final evaluation and must never "
            "enter the training split."
        )


def assert_split_allowed(split: str | None) -> None:
    """Raise if the split is sealed_test."""
    if split and SEALED_SPLIT_PREFIX in split.lower():
        raise ValueError(
            f"Refusing to collect training data with split='{split}'. "
            "Sealed-test splits are reserved for final evaluation."
        )
