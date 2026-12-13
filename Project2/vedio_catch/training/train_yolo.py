"""Train the YOLOv8n-pose canvas detector (needs ``ultralytics``, see requirements-yolo.txt).

From the repository root, the three stages that produced weights/canvas_yolov8n_pose.pt:

    python -m Project2.vedio_catch.training.gen_synth --train 6000 --val 500 --profile base
    python -m Project2.vedio_catch.training.train_yolo synth        # 40 epochs, imgsz 640, from yolov8n-pose.pt
    python -m Project2.vedio_catch.training.gen_synth --train 3000 --val 200 --offset 10000 --profile closeup
    python -m Project2.vedio_catch.training.train_yolo closeup      # 30 epochs, imgsz 960, from stage 1
    python -m Project2.vedio_catch.training.record_labels --camera 0   # real DJI frames, SIFT labels
    python -m Project2.vedio_catch.training.train_yolo finetune     # 20 epochs, synthetic + real (x8)
    python -m Project2.vedio_catch.training.gen_synth --train 3000 --val 200 --offset 20000 --profile steep
    python -m Project2.vedio_catch.training.train_yolo finetune --init finetune --name finetune2
    python -m Project2.vedio_catch.training.train_yolo export --name finetune2   # -> weights/ (+ --coreml)

Runs go to Project2/vedio_catch/data/yolo/runs/ (git-ignored).  The real frames are split by
time: the first 80 % train, the last 20 % are held out (real_test.txt) for evaluate.py.
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]                 # Project2/vedio_catch
DATA = ROOT / "data" / "yolo"
SYNTH, REAL, RUNS = DATA / "synth", DATA / "real", DATA / "runs"
WEIGHTS = ROOT / "weights" / "canvas_yolov8n_pose.pt"
COMMON = dict(fliplr=0.0, mosaic=0.0, degrees=0, scale=0.2, translate=0.1, hsv_h=0.02,
              workers=8, seed=0, plots=False, verbose=False, exist_ok=True)


def best(name: str) -> Path:
    found = sorted(RUNS.rglob(f"{name}/weights/best.pt"))
    if not found:
        raise FileNotFoundError(f"no run '{name}' under {RUNS}; run that stage first")
    return found[-1]


def real_split(train_fraction: float = 0.8):
    frames = sorted((REAL / "images").glob("*.jpg"))
    if not frames:
        raise FileNotFoundError(f"no real frames in {REAL / 'images'}; run training.record_labels first")
    cut = int(len(frames) * train_fraction)
    return frames[:cut], frames[cut:]


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("stage", choices=("synth", "closeup", "finetune", "export"))
    p.add_argument("--epochs", type=int, default=None)
    p.add_argument("--real-repeat", type=int, default=8, help="oversampling of real frames in finetune")
    p.add_argument("--init", default="closeup", help="finetune: run to start from")
    p.add_argument("--name", default="finetune", help="finetune: run name / export: run to export")
    p.add_argument("--coreml", action="store_true", help="export: also write a CoreML package for iOS")
    a = p.parse_args(argv)
    from ultralytics import YOLO

    if a.stage == "synth":
        YOLO("yolov8n-pose.pt").train(data=str(SYNTH / "data.yaml"), epochs=a.epochs or 40, imgsz=640, batch=32,
                                      project=str(RUNS), name="synth", **COMMON)
    elif a.stage == "closeup":
        YOLO(str(best("synth"))).train(data=str(SYNTH / "data.yaml"), epochs=a.epochs or 30, imgsz=960, batch=16,
                                       project=str(RUNS), name="closeup", **COMMON)
    elif a.stage == "finetune":
        train_real, test_real = real_split()
        synth_train = sorted((SYNTH / "images" / "train").glob("*.jpg"))
        synth_val = sorted((SYNTH / "images" / "val").glob("*.jpg"))[::3]
        (DATA / "ft_train.txt").write_text("\n".join(map(str, synth_train + train_real * a.real_repeat)) + "\n")
        (DATA / "ft_val.txt").write_text("\n".join(map(str, synth_val + test_real)) + "\n")
        (DATA / "real_test.txt").write_text("\n".join(map(str, test_real)) + "\n")
        (DATA / "ft.yaml").write_text(f"path: {DATA.as_posix()}\ntrain: ft_train.txt\nval: ft_val.txt\n"
                                      "kpt_shape: [4, 3]\nflip_idx: [1, 0, 3, 2]\nnames:\n  0: game_viewport\n")
        print(f"{len(synth_train)} synthetic + {len(train_real)} real x{a.real_repeat}; {len(test_real)} real held out")
        YOLO(str(best(a.init))).train(data=str(DATA / "ft.yaml"), epochs=a.epochs or 20, imgsz=640, batch=32,
                                      lr0=0.002, project=str(RUNS), name=a.name, **COMMON)
    else:
        src = best(a.name)
        WEIGHTS.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, WEIGHTS)
        print(f"{src} -> {WEIGHTS}")
        if a.coreml:
            print(YOLO(str(WEIGHTS)).export(format="coreml", imgsz=640, nms=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
