"""Live camera (e.g. DJI in webcam/UVC mode) -> automatically located game canvas.

From the repository root:

    # which camera index is the DJI?  saves one snapshot per index into data/live/
    python -m Project2.vedio_catch.src.live_camera --list
    # run: calibrate automatically, then show the rectified 240x160 frame live
    python -m Project2.vedio_catch.src.live_camera --camera 1

Windows: two windows.  "camera" shows the camera image with the detected canvas
outline; "rectified" shows the V8 observation (uint8 [160,240]) enlarged 3x.

Keys:  c = recalibrate now,  s = save camera frame + rectified frame + corners,
       q / Esc = quit.

Calibration grabs several frames, detects the canvas in each (auto_corners)
and keeps the median corners, because a still camera only needs them once.
With --track SECONDS the detector re-runs in a background thread that often;
if the new corners move by more than --move-px game pixels (camera bumped),
they replace the old ones, otherwise they are blended in slowly.

For other code: ``LiveCanvas`` gives ``read() -> (camera_bgr, gray160x240)``.
"""

from __future__ import annotations

import argparse
import threading
import time
from pathlib import Path

import cv2
import numpy as np

from . import annotation, rectify
from .auto_corners import DEFAULT_LIBRARY_GLOBS, CanvasDetector, median_corners

OUT_DIR = Path(__file__).resolve().parents[1] / "data" / "live"
BACKEND = cv2.CAP_DSHOW if hasattr(cv2, "CAP_DSHOW") else cv2.CAP_ANY


def open_camera(index: int, width: int, height: int, fps: int | None = None) -> cv2.VideoCapture:
    capture = cv2.VideoCapture(index, BACKEND)
    if not capture.isOpened():
        capture = cv2.VideoCapture(index)
    if not capture.isOpened():
        raise RuntimeError(f"Cannot open camera {index}")
    capture.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    capture.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    if fps:
        capture.set(cv2.CAP_PROP_FPS, fps)
    capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)      # keep latency low where supported
    return capture


def list_cameras(max_index: int, width: int, height: int) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for index in range(max_index + 1):
        try:
            capture = open_camera(index, width, height)
        except RuntimeError:
            print(f"camera {index}: not available")
            continue
        ok, frame = False, None
        for _ in range(10):                         # some cameras deliver black frames first
            ok, frame = capture.read()
        size = (int(capture.get(cv2.CAP_PROP_FRAME_WIDTH)), int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT)))
        capture.release()
        if not ok or frame is None:
            print(f"camera {index}: opened but no frame")
            continue
        path = annotation.write_image(OUT_DIR / f"camera_{index}.jpg", frame)
        print(f"camera {index}: {size[0]}x{size[1]}  snapshot -> {path}")


class LiveCanvas:
    """Camera reader with automatic canvas calibration (and optional tracking)."""

    def __init__(self, capture, detector: CanvasDetector, calib_frames: int = 5,
                 track_seconds: float = 0.0, move_px: float = 3.0):
        self.capture = capture
        self.detector = detector
        self.calib_frames = calib_frames
        self.track_seconds = track_seconds
        self.move_px = move_px
        self.corners = None
        self.status = "not calibrated"
        self._latest = None
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._tracker = None

    def grab(self) -> np.ndarray:
        ok, frame = self.capture.read()
        if not ok or frame is None:
            raise RuntimeError("Camera returned no frame")
        with self._lock:
            self._latest = frame
        return frame

    def calibrate(self) -> bool:
        found = []
        for _ in range(self.calib_frames * 3):
            if len(found) >= self.calib_frames:
                break
            result = self.detector.detect(self.grab())
            if result is not None:
                found.append(result)
        if not found:
            self.status = "calibration FAILED: is the game visible? (same track as the library)"
            return False
        self.corners = median_corners(found)
        spread = max(float(np.max(np.linalg.norm(d.corners - self.corners, axis=1))) for d in found)
        spread /= rectify.camera_px_per_game_px(self.corners)
        self.status = (f"calibrated from {len(found)} frames, spread {spread:.2f} game px, "
                       f"{rectify.camera_px_per_game_px(self.corners):.1f} camera px / game px")
        return True

    def start_tracking(self) -> None:
        if self.track_seconds <= 0 or self._tracker is not None:
            return
        self._tracker = threading.Thread(target=self._track, daemon=True)
        self._tracker.start()

    def _track(self) -> None:
        while not self._stop.wait(self.track_seconds):
            with self._lock:
                frame = None if self._latest is None else self._latest.copy()
            if frame is None or self.corners is None:
                continue
            result = self.detector.detect(frame)
            if result is None:
                continue
            moved = np.max(np.linalg.norm(result.corners - self.corners, axis=1))
            moved /= rectify.camera_px_per_game_px(self.corners)
            if moved > self.move_px:
                self.corners = result.corners           # camera was moved: jump
                self.status = f"camera moved ({moved:.1f} game px), re-located"
            else:
                self.corners = 0.8 * self.corners + 0.2 * result.corners

    def read(self):
        """Return (camera BGR frame, rectified uint8[160,240] or None)."""
        frame = self.grab()
        corners = self.corners
        gray = None if corners is None else rectify.rectify_gray(frame, corners, footprint=0.0)
        return frame, gray

    def close(self) -> None:
        self._stop.set()
        self.capture.release()


def _draw(frame, corners, status, fps):
    view = frame.copy()
    if corners is not None:
        cv2.polylines(view, [np.round(corners).astype(np.int32)], True, (60, 220, 60), 3)
        for (x, y), name in zip(corners, ("TL", "TR", "BR", "BL")):
            cv2.putText(view, name, (int(x) + 6, int(y) - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 220, 255), 2)
    cv2.putText(view, f"{fps:4.1f} fps  {status}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 220, 255), 2)
    scale = min(1.0, 1280 / view.shape[1])
    return cv2.resize(view, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--camera", type=int, default=0, help="camera index (see --list)")
    parser.add_argument("--list", action="store_true", help="probe camera indices 0..--max-index and exit")
    parser.add_argument("--max-index", type=int, default=4)
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--library", nargs="+", default=list(DEFAULT_LIBRARY_GLOBS))
    parser.add_argument("--max-references", type=int, default=80)
    parser.add_argument("--calib-frames", type=int, default=5)
    parser.add_argument("--track", type=float, default=0.0,
                        help="re-detect every N seconds in the background (0 = off)")
    parser.add_argument("--move-px", type=float, default=3.0)
    args = parser.parse_args(argv)

    if args.list:
        list_cameras(args.max_index, args.width, args.height)
        return 0

    print("loading reference frames ...", flush=True)
    detector = CanvasDetector.from_globs(args.library, max_references=args.max_references)
    capture = open_camera(args.camera, args.width, args.height, args.fps)
    size = (int(capture.get(cv2.CAP_PROP_FRAME_WIDTH)), int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT)))
    print(f"camera {args.camera}: {size[0]}x{size[1]}, {len(detector.references)} references", flush=True)
    live = LiveCanvas(capture, detector, args.calib_frames, args.track, args.move_px)
    for _ in range(10):
        live.grab()                                     # let exposure settle
    live.calibrate()
    print(live.status, flush=True)
    live.start_tracking()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    times = []
    try:
        while True:
            frame, gray = live.read()
            now = time.perf_counter()
            times = [t for t in times if now - t < 1.0] + [now]
            cv2.imshow("camera", _draw(frame, live.corners, live.status, len(times)))
            if gray is not None:
                cv2.imshow("rectified", cv2.resize(gray, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST))
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):
                break
            if key == ord("c"):
                live.calibrate()
                print(live.status, flush=True)
            if key == ord("s") and live.corners is not None:
                stamp = time.strftime("%Y%m%d_%H%M%S")
                photo = annotation.write_image(OUT_DIR / f"live_{stamp}.png", frame)
                annotation.write_image(OUT_DIR / f"live_{stamp}_rectified.png", gray)
                annotation.save_annotation(OUT_DIR / f"live_{stamp}_auto_corners.json", photo, None,
                                           (frame.shape[1], frame.shape[0]), live.corners)
                print(f"saved {photo}", flush=True)
    finally:
        live.close()
        cv2.destroyAllWindows()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
