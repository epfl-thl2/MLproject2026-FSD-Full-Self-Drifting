"""Live camera (e.g. DJI in webcam mode) -> locked game canvas -> rectified 240x160, via CanvasTracker.

From the repository root:

    python -m Project2.vedio_catch.src.live_canvas --camera 0                 # YOLO (default)
    python -m Project2.vedio_catch.src.live_canvas --camera 0 --backend sift  # SIFT, Peach Circuit

Windows: "camera" (green = locked corners, red = this frame's detection, status line) and
"rectified" (the uint8[160,240] observation enlarged 3x; hidden while not "ok").
Keys: c = recalibrate, f = free mode on/off (rectify with every frame's own detection, to see
jitter), s = save camera frame + rectified + corners to data/live/, q / Esc = quit.
--headless N runs N frames without windows and prints fps / status / detection jitter.

The older SIFT-only viewer (live_camera.py) is unchanged.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import cv2
import numpy as np

from . import annotation, rectify
from .canvas_tracker import CanvasTracker, game_px_distance, make_detector
from .live_camera import open_camera

OUT_DIR = Path(__file__).resolve().parents[1] / "data" / "live"


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--camera", type=int, default=0)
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
    capture = open_camera(a.camera, a.width, a.height)
    for _ in range(10):
        capture.read()
    print(f"camera {a.camera}: {int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))}x"
          f"{int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))}, backend {a.backend}", flush=True)

    free, stamps, jitter, last_status, n = a.free, [], [], None, 0
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    try:
        while True:
            ok, frame = capture.read()
            if not ok or frame is None:
                print("camera returned no frame (is another program using it?)")
                return 1
            n += 1
            obs = tracker.update(frame)
            if obs.status != last_status or obs.status == "moved":
                print(f"[{obs.frame_id}] {obs.status}: {obs.reason}", flush=True)
                last_status = obs.status
            gray = obs.gray
            if free and obs.status == "ok" and obs.detected is not None:
                gray = rectify.rectify_gray(frame, obs.detected, footprint=0.0)
            if obs.status == "ok" and obs.detected is not None and obs.corners is not None:
                jitter.append(game_px_distance(obs.detected, obs.corners, obs.corners))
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
                              f"conf {obs.confidence:.2f}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 220, 255), 2)
            scale = min(1.0, 1280 / view.shape[1])
            cv2.imshow("camera", cv2.resize(view, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA))
            if gray is not None:
                cv2.imshow("rectified", cv2.resize(gray, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST))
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
                (OUT_DIR / f"live_{stamp}_corners.json").write_text(json.dumps(
                    {"backend": a.backend, "corners": np.round(obs.corners, 2).tolist(), "status": obs.status}))
                print(f"saved {photo}", flush=True)
    finally:
        capture.release()
        cv2.destroyAllWindows()
    if a.headless:
        fps = (len(stamps) - 1) / (stamps[-1] - stamps[0]) if len(stamps) > 2 else 0.0
        print(f"frames {n}, last status {obs.status}, loop {fps:.1f} fps")
        if jitter:
            j = np.array(jitter)
            print(f"per-frame detection vs locked corners (game px): median {np.median(j):.2f} "
                  f"p90 {np.percentile(j, 90):.2f} max {j.max():.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
