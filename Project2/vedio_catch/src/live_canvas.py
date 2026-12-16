"""Live camera (e.g. DJI in webcam mode) -> locked game canvas -> rectified 240x160 -> frozen V8.

From the repository root:

    python -m Project2.vedio_catch.src.live_canvas --camera 0                 # YOLO (default)
    python -m Project2.vedio_catch.src.live_canvas --camera 0 --backend sift  # SIFT, Peach Circuit
    python -m Project2.vedio_catch.src.live_canvas --video capture.mp4        # recorded camera video

Windows: "camera" (green = locked corners, red = this frame's detection, status line) and
"rectified -> V8" (the uint8[160,240] observation enlarged 3x with the V8 action and its class
probabilities underneath; hidden while not "ok").  The probabilities are the policy's raw
softmax, before the driving steering limiter.  --no-v8 shows the rectified frame only.
Keys: c = recalibrate, f = free mode on/off (rectify with every frame's own detection, to see
jitter), s = save camera frame + rectified + corners (+ V8 output) to data/live/, q / Esc = quit.
--headless N runs N frames without windows; --video also stops at the end of the video.  On exit
it prints fps, status counts, detection jitter and the V8 action counts.

The older SIFT-only viewer (live_camera.py) is unchanged.
"""

from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

from . import annotation, rectify
from .canvas_tracker import CanvasTracker, game_px_distance, make_detector
from .compare_v8 import DEFAULT_CHECKPOINT, V8
from .live_camera import open_camera

OUT_DIR = Path(__file__).resolve().parents[1] / "data" / "live"


def policy_panel(gray: np.ndarray, labels=None, probabilities=None, zoom: int = 3) -> np.ndarray:
    """Rectified frame enlarged ``zoom`` times, with the V8 action and class bars underneath."""
    tile = cv2.cvtColor(cv2.resize(gray, None, fx=zoom, fy=zoom, interpolation=cv2.INTER_NEAREST),
                        cv2.COLOR_GRAY2BGR)
    if probabilities is None:
        return tile
    width, row = tile.shape[1], 24
    panel = np.zeros((34 + row * len(labels), width, 3), np.uint8)
    best = int(np.argmax(probabilities))
    cv2.putText(panel, f"V8 action: {labels[best]}", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                (60, 220, 60), 2, cv2.LINE_AA)
    bar_x, bar_max = 110, width - 170
    for i, (label, p) in enumerate(zip(labels, probabilities)):
        y = 34 + i * row
        colour = (60, 220, 60) if i == best else (150, 150, 150)
        end = bar_x + int(round(float(p) * bar_max))
        cv2.rectangle(panel, (bar_x, y + 5), (max(bar_x + 1, end), y + row - 5), colour, -1)
        cv2.putText(panel, label, (8, y + 17), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (230, 230, 230), 1, cv2.LINE_AA)
        cv2.putText(panel, f"{float(p):.2f}", (end + 6, y + 17), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                    (230, 230, 230), 1, cv2.LINE_AA)
    return np.vstack([tile, panel])


def default_device() -> str:
    import torch

    return "cuda" if torch.cuda.is_available() else "cpu"


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--camera", type=int, default=0)
    p.add_argument("--video", default=None, help="read this video file instead of a camera")
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--height", type=int, default=1080)
    p.add_argument("--backend", choices=("yolo", "sift"), default="yolo")
    p.add_argument("--weights", default=None, help="YOLO weights (default: weights/canvas_yolov8n_pose.pt)")
    p.add_argument("--imgsz", type=int, default=640)
    p.add_argument("--no-refine", action="store_true", help="YOLO without border-line refinement")
    p.add_argument("--calib-frames", type=int, default=None, help="default 10 (yolo) / 5 (sift)")
    p.add_argument("--move-px", type=float, default=4.0)
    p.add_argument("--move-frames", type=int, default=10)
    p.add_argument("--free", action="store_true", help="start in free mode")
    p.add_argument("--headless", type=int, default=0)
    p.add_argument("--checkpoint", default=str(DEFAULT_CHECKPOINT), help="frozen V8 policy checkpoint")
    p.add_argument("--device", default=None, help="torch device for V8 (default: cuda if available)")
    p.add_argument("--no-v8", action="store_true", help="rectify only; do not run the policy")
    a = p.parse_args(argv)

    if a.backend == "yolo":
        kwargs = {"imgsz": a.imgsz, "refine": not a.no_refine}
        if a.weights:
            kwargs["weights"] = a.weights
        detector, monitor, calib = make_detector("yolo", **kwargs), True, a.calib_frames or 10
    else:
        print("loading SIFT reference frames ...", flush=True)
        detector, monitor, calib = make_detector("sift"), False, a.calib_frames or 5
    tracker = CanvasTracker(detector, calib_frames=calib, monitor=monitor,
                            move_px=a.move_px, move_frames=a.move_frames)
    policy = None
    if not a.no_v8:
        device = a.device or default_device()
        policy = V8(Path(a.checkpoint), device)
        print(f"V8: {Path(a.checkpoint).name} on {device}, classes {list(policy.labels)}", flush=True)
    if a.video:
        capture = cv2.VideoCapture(str(a.video))
        if not capture.isOpened():
            raise SystemExit(f"cannot open video {a.video}")
        source = f"video {a.video}"
    else:
        capture = open_camera(a.camera, a.width, a.height)
        for _ in range(10):
            capture.read()
        source = f"camera {a.camera}"
    print(f"{source}: {int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))}x"
          f"{int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))}, backend {a.backend}", flush=True)

    free, stamps, jitter, last_status, n = a.free, [], [], None, 0
    obs, statuses, actions, policy_ms = None, Counter(), Counter(), []
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    try:
        while True:
            ok, frame = capture.read()
            if not ok or frame is None:
                if a.video:
                    break                                   # end of the recording
                print("camera returned no frame (is another program using it?)")
                return 1
            n += 1
            obs = tracker.update(frame)
            statuses[obs.status] += 1
            if obs.status != last_status or obs.status == "moved":
                print(f"[{obs.frame_id}] {obs.status}: {obs.reason}", flush=True)
                last_status = obs.status
            gray = obs.gray
            if free and obs.status == "ok" and obs.detected is not None:
                gray = rectify.rectify_gray(frame, obs.detected, footprint=0.0)
            if obs.status == "ok" and obs.detected is not None and obs.corners is not None:
                jitter.append(game_px_distance(obs.detected, obs.corners, obs.corners))
            action, probabilities = None, None
            if policy is not None and gray is not None:
                t0 = time.perf_counter()
                index, probabilities = policy.predict(gray[None])
                policy_ms.append((time.perf_counter() - t0) * 1000.0)
                action, probabilities = policy.labels[int(index[0])], probabilities[0]
                actions[action] += 1
            now = time.perf_counter()
            stamps = [t for t in stamps if now - t < 1.0] + [now]

            if a.headless:
                if n >= a.headless:
                    break
                continue
            view = frame.copy()
            if obs.corners is not None:
                cv2.polylines(view, [np.round(obs.corners).astype(np.int32)], True, (60, 220, 60), 3)
            if obs.detected is not None:
                cv2.polylines(view, [np.round(obs.detected).astype(np.int32)], True, (0, 0, 255), 1)
            cv2.putText(view, f"{len(stamps):2d} fps  {'FREE' if free else 'LOCKED'}  {obs.status}  "
                              f"conf {obs.confidence:.2f}" + (f"  V8 {action}" if action else ""),
                        (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 220, 255), 2)
            scale = min(1.0, 1280 / view.shape[1])
            cv2.imshow("camera", cv2.resize(view, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA))
            if gray is not None:
                labels = None if policy is None else policy.labels
                cv2.imshow("rectified -> V8", policy_panel(gray, labels, probabilities))
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):
                break
            if key == ord("c"):
                tracker.recalibrate()
            if key == ord("f"):
                free = not free
            if key == ord("s") and gray is not None:
                stamp = time.strftime("%Y%m%d_%H%M%S")
                photo = annotation.write_image(OUT_DIR / f"live_{stamp}.png", frame)
                annotation.write_image(OUT_DIR / f"live_{stamp}_rectified.png", gray)
                record = {"backend": a.backend, "corners": np.round(obs.corners, 2).tolist(), "status": obs.status}
                if action is not None:
                    record["v8"] = {"action": action,
                                    "probabilities": dict(zip(policy.labels, np.round(probabilities, 4).tolist()))}
                (OUT_DIR / f"live_{stamp}_corners.json").write_text(json.dumps(record))
                print(f"saved {photo}", flush=True)
    finally:
        capture.release()
        cv2.destroyAllWindows()
    # Summary after both headless and window runs.
    fps = (len(stamps) - 1) / (stamps[-1] - stamps[0]) if len(stamps) > 2 else 0.0
    print(f"frames {n}, last status {obs.status if obs else 'none'}, loop {fps:.1f} fps")
    print("status counts: " + ", ".join(f"{k} {v}" for k, v in statuses.most_common()))
    if jitter:
        j = np.array(jitter)
        print(f"per-frame detection vs locked corners (game px): median {np.median(j):.2f} "
              f"p90 {np.percentile(j, 90):.2f} max {j.max():.2f}")
    if policy_ms:
        print("V8 actions: " + ", ".join(f"{k} {v}" for k, v in actions.most_common())
              + f"; V8 time median {np.median(policy_ms):.1f} ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
