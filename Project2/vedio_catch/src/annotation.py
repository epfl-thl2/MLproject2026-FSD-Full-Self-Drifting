"""Image/video loading and the corner-annotation JSON format.

``cv2.imread``/``cv2.imwrite`` cannot open Windows paths with non-ASCII
characters, so images go through numpy file IO plus ``imdecode``/``imencode``.
iPhone HEIC photos are not readable by OpenCV: set the camera to "Most
Compatible" (JPEG) or export JPEG first.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import cv2
import numpy as np

from . import rectify

VIDEO_SUFFIXES = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm"}
CONVENTION = (
    "outer edge of the game canvas; camera pixel coordinates with pixel "
    "centres on integers; order follows the upright game content"
)


def is_video(path: str | Path) -> bool:
    return Path(path).suffix.lower() in VIDEO_SUFFIXES


def read_image(path: str | Path) -> np.ndarray:
    """Read an image file as uint8 BGR [H,W,3]."""
    data = np.fromfile(str(path), dtype=np.uint8)
    image = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"Cannot decode image: {path}")
    return image


def write_image(path: str | Path, image: np.ndarray) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, encoded = cv2.imencode(path.suffix or ".png", image)
    if not ok:
        raise ValueError(f"Cannot encode image for {path}")
    encoded.tofile(str(path))
    return path


def read_video_frame(path: str | Path, frame_index: int = 0) -> np.ndarray:
    """Read one frame (uint8 BGR) from a video file."""
    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        raise ValueError(f"Cannot open video: {path}")
    try:
        count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        if frame_index < 0 or (count > 0 and frame_index >= count):
            raise ValueError(f"frame {frame_index} outside 0..{count - 1} in {path}")
        capture.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
        ok, frame = capture.read()
    finally:
        capture.release()
    if not ok or frame is None:
        raise ValueError(f"Cannot read frame {frame_index} from {path}")
    return frame


def load_frame(path: str | Path, frame_index: int | None = None) -> np.ndarray:
    """Load an image, or frame ``frame_index`` (default 0) of a video."""
    if is_video(path):
        return read_video_frame(path, 0 if frame_index is None else int(frame_index))
    return read_image(path)


def annotation_stem(path: str | Path, frame_index: int | None) -> str:
    stem = Path(path).stem
    if is_video(path):
        stem += f"_f{0 if frame_index is None else int(frame_index):06d}"
    return stem


def output_layout(source: str | Path, frame_index: int | None = None,
                  out_dir: str | Path | None = None,
                  sample: int | None = None) -> tuple[Path, str]:
    """Group artifacts by capture; infer sN from the nearest sampleN folder."""
    source = Path(source).resolve()
    if sample is None:
        for parent in source.parents:
            match = re.fullmatch(r"sample(\d+)", parent.name, re.IGNORECASE)
            if match:
                sample = int(match[1])
                break
    stem = annotation_stem(source, frame_index)
    prefix = f"s{sample}_" if sample is not None else ""
    root = Path(out_dir) if out_dir is not None else source.parent
    return root / stem, prefix + stem


def save_annotation(path: str | Path, source: str | Path, frame_index: int | None,
                    image_size: tuple[int, int], corners) -> Path:
    quad = rectify.as_corners(corners)
    payload = {
        "source": str(Path(source).resolve()),
        "frame_index": None if frame_index is None else int(frame_index),
        "image_size": [int(image_size[0]), int(image_size[1])],
        "corners": [[round(float(x), 2), round(float(y), 2)] for x, y in quad],
        "corner_order": list(rectify.CORNER_NAMES),
        "convention": CONVENTION,
    }
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def load_annotation(path: str | Path) -> dict:
    """Read an annotation; ``corners`` becomes a float64 [4,2] array."""
    path = Path(path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["corners"] = rectify.as_corners(payload["corners"])
    source = Path(payload["source"])
    if not source.exists():
        # Support both the old flat layout and the new per-image subfolder.
        for folder in (path.parent, path.parent.parent):
            sibling = folder / source.name
            if sibling.exists():
                payload["source"] = str(sibling.resolve())
                break
    return payload
