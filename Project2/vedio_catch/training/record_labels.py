r"""Collect real YOLO training data: camera frames auto-labelled by the SIFT canvas detector.

    python -m Project2.vedio_catch.training.record_labels --camera 0     (from the repository root)

Move the camera slowly around the screen (front, left/right, up/down, tilted, near/far).
Roughly one frame per second is labelled (SIFT takes ~0.7-1 s); kept frames go to data/yolo/real/ (git-ignored).
A frame is kept only if SIFT finds the canvas with enough inliers AND the rectified HUD top
strip (LAP / item box / TIME) lines up with the matched reference frame (score >= --min-hud).

Window "record": green = saved, orange = rejected, red text = not found.
Keys: p = pause/resume, q / Esc = quit.   --headless N: no window, stop after N attempts.
"""
import argparse, csv, threading, time
from pathlib import Path
import cv2, numpy as np

REPO = Path(__file__).resolve().parents[3]
from Project2.vedio_catch.src import rectify, annotation
from Project2.vedio_catch.src.live_camera import open_camera
from Project2.vedio_catch.src.auto_corners import CanvasDetector

OUT = REPO / "Project2" / "vedio_catch" / "data" / "yolo" / "real"
SAVE_W, SAVE_H = 1280, 720


class Grabber(threading.Thread):
    """Keeps only the newest camera frame so detection never works on a stale one."""
    def __init__(self, cap):
        super().__init__(daemon=True); self.cap = cap; self.frame = None; self.lock = threading.Lock(); self.stop = False
    def run(self):
        while not self.stop:
            ok, f = self.cap.read()
            if ok and f is not None:
                with self.lock: self.frame = f
    def latest(self):
        with self.lock: return None if self.frame is None else self.frame.copy()


def hud_score(frame, corners, ref_gray):
    """NCC of the top HUD strip (static LAP / item box / TIME glyphs) between rectified and reference."""
    g = rectify.rectify_gray(frame, corners, footprint=0.0).astype(np.float32)
    r = ref_gray.astype(np.float32)
    a, b = g[2:22, :], r[2:22, :]
    a = (a - a.mean()) / (a.std() + 1e-6); b = (b - b.mean()) / (b.std() + 1e-6)
    return float((a * b).mean())


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--camera", type=int, default=0)
    p.add_argument("--min-inliers", type=int, default=40)
    p.add_argument("--min-hud", type=float, default=0.5)
    p.add_argument("--headless", type=int, default=0)
    a = p.parse_args()

    for s in ("images", "labels", "preview"): (OUT / s).mkdir(parents=True, exist_ok=True)
    log_path = OUT / "log.csv"; new = not log_path.exists()
    log = open(log_path, "a", newline=""); w = csv.writer(log)
    if new: w.writerow(["name", "kept", "inliers_coarse", "inliers_refine", "hud_score", "cam_px_per_game_px", "corners"])

    print("loading SIFT reference frames ...", flush=True)
    det = CanvasDetector.from_globs()
    refs = {}
    for pat in ("Project2/prediction/prediction_data/lap01/frames", "Project2/prediction/prediction_data/manual_lap_*/frames"):
        for f in (REPO).glob(pat + "/*.png"): refs[f.name] = f
    cap = open_camera(a.camera, 1920, 1080)
    g = Grabber(cap); g.start()
    while g.latest() is None: time.sleep(0.05)
    kept = tried = 0; paused = False; msg = "starting"
    try:
        while True:
            frame = g.latest()
            if not paused:
                tried += 1
                d = det.detect(frame)
                if d is None:
                    msg, colour, quad = "not found", (0, 0, 255), None
                else:
                    quad = d.corners
                    ref = annotation.read_image(refs[d.reference]) if d.reference in refs else None
                    ref = ref if ref is None or ref.ndim == 2 else cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY)
                    hs = hud_score(frame, quad, ref) if ref is not None else 0.0
                    scale = rectify.camera_px_per_game_px(quad)
                    ok = d.inliers_refine >= a.min_inliers and hs >= a.min_hud
                    name = time.strftime("%Y%m%d_%H%M%S") + f"_{tried:05d}"
                    if ok:
                        kept += 1
                        H, W = frame.shape[:2]; sx, sy = SAVE_W / W, SAVE_H / H
                        img = cv2.resize(frame, (SAVE_W, SAVE_H), interpolation=cv2.INTER_AREA)
                        k = (quad + 0.5) * [sx, sy] - 0.5
                        x0, y0 = k.min(0); x1, y1 = k.max(0)
                        vals = [(x0 + x1) / 2 / SAVE_W, (y0 + y1) / 2 / SAVE_H, (x1 - x0) / SAVE_W, (y1 - y0) / SAVE_H]
                        for px, py in k: vals += [px / SAVE_W, py / SAVE_H, 2]
                        cv2.imwrite(str(OUT / "images" / f"{name}.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 92])
                        (OUT / "labels" / f"{name}.txt").write_text("0 " + " ".join(f"{v:.6f}" if not isinstance(v, int) else str(v) for v in vals) + "\n")
                        if kept % 10 == 1:
                            v = img.copy(); cv2.polylines(v, [np.round(k).astype(np.int32)], True, (0, 255, 0), 2)
                            cv2.imwrite(str(OUT / "preview" / f"{name}.jpg"), v)
                    w.writerow([name, int(ok), d.inliers_coarse, d.inliers_refine, round(hs, 3), round(scale, 2),
                                ";".join(f"{x:.1f},{y:.1f}" for x, y in quad)]); log.flush()
                    colour = (0, 220, 0) if ok else (0, 140, 255)
                    msg = f"{'SAVED' if ok else 'rejected'}  inliers {d.inliers_refine}  hud {hs:.2f}  {scale:.1f} cam px/game px"
                print(f"[{tried}] kept {kept}: {msg}", flush=True)
            if a.headless:
                if tried >= a.headless: break
                continue
            view = frame.copy()
            if not paused and quad is not None:
                cv2.polylines(view, [np.round(quad).astype(np.int32)], True, colour, 3)
            cv2.putText(view, f"{'PAUSED  ' if paused else ''}kept {kept} / tried {tried}   {msg}", (10, 35),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 220, 255), 2)
            cv2.imshow("record", cv2.resize(view, None, fx=0.6, fy=0.6, interpolation=cv2.INTER_AREA))
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27): break
            if key == ord("p"): paused = not paused
    finally:
        g.stop = True; time.sleep(0.1); cap.release(); log.close(); cv2.destroyAllWindows()
    print(f"done: kept {kept} of {tried} -> {OUT}")


if __name__ == "__main__":
    main()
