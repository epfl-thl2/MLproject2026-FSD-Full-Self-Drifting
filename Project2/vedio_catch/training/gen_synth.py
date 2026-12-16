"""Synthetic YOLOv8-pose training data: the GBA canvas in an mGBA window on a desktop, seen by a camera.

From the repository root (needs the recorded frames in Project2/prediction/prediction_data/*/frames):

    python -m Project2.vedio_catch.training.gen_synth --train 6000 --val 500 --profile base
    python -m Project2.vedio_catch.training.gen_synth --train 3000 --val 200 --offset 10000 --profile closeup

Output: Project2/vedio_catch/data/yolo/synth/{images,labels}/{train,val} + data.yaml (git-ignored).
Label: class 0 ``game_viewport``, bbox + 4 keypoints = outer canvas corners TL,TR,BR,BL in the
rectify.py convention (pixel centres on integers).  The released weights used ``base`` (6000),
``closeup`` (3000 more close-ups with stronger moire) and ``steep`` (3000 true 3-D camera poses with
yaw/pitch up to 60 degrees).

Each sample: random desktop (gradient / room photo + editor-like windows + colourful distractor
pictures), an mGBA window (title/menu bar, optional black letterbox, nearest/linear upscale
1-6.5x or full height), a monitor bezel, a perspective view of the monitor (yaw/pitch/roll,
zoomed in or out, whole canvas kept inside the frame), then camera effects: exposure,
gamma, colour cast, moire, glare, defocus / motion blur, noise, JPEG.  8 % negatives.
"""
import argparse
from multiprocessing import Pool
from pathlib import Path
import glob

import cv2
import numpy as np

REPO = Path(__file__).resolve().parents[3]
OUT = REPO / "Project2" / "vedio_catch" / "data" / "yolo" / "synth"  # --out overrides
W, H = 1280, 720
PROFILE = {"base": dict(full_height=.15, zoom_max=1.25, moire_p=.4, moire_amp=.12, moire_f=(.3, 1.2), moire_a=(.3, 1.2)),
           "closeup": dict(full_height=.4, zoom_max=2.2, moire_p=.65, moire_amp=.3, moire_f=(.15, 1.5), moire_a=(0, 3.14)),
           # true 3-D camera pose: steep yaw / pitch (strong keystone) and visible roll
           "steep": dict(full_height=.3, zoom_max=1.8, moire_p=.5, moire_amp=.2, moire_f=(.15, 1.5), moire_a=(0, 3.14),
                         pose3d=True, yaw=60, pitch=60, roll=8)}
P = PROFILE["base"]


def game_frames():
    files = []
    for d in sorted(glob.glob(str(REPO / "Project2/prediction/prediction_data/*/frames"))):
        fs = sorted(glob.glob(d + "/*.png"))
        files += fs[:: max(1, len(fs) // 150)]
    return files

def room_photos():
    fs = [REPO / "Project2/vedio_catch/data/live/camera_0.jpg"]
    return [cv2.imread(str(f)) for f in fs if f.exists()]

def rand_desktop(rng, w, h, rooms):
    kind = rng.integers(4)
    if kind == 0 and rooms:
        r = rooms[rng.integers(len(rooms))]
        x, y = rng.integers(0, r.shape[1] // 3), rng.integers(0, r.shape[0] // 3)
        img = cv2.resize(r[y:, x:], (w, h))
    else:
        c1, c2 = rng.integers(0, 256, 3), rng.integers(0, 256, 3)
        t = np.linspace(0, 1, w)[None, :, None] * rng.uniform(0, 1) + np.linspace(0, 1, h)[:, None, None] * rng.uniform(0, 1)
        t = (t / max(t.max(), 1e-6))
        img = (c1 * (1 - t) + c2 * t).astype(np.uint8)
    # random windows (editors, browsers...)
    for _ in range(rng.integers(0, 6)):
        ww, hh = rng.integers(w // 8, w // 1.5), rng.integers(h // 8, h // 1.2)
        x, y = rng.integers(-ww // 4, w - ww // 2), rng.integers(-hh // 4, h - hh // 2)
        dark = rng.random() < 0.6
        fill = rng.integers(15, 60, 3) if dark else rng.integers(200, 256, 3)
        cv2.rectangle(img, (int(x), int(y)), (int(x + ww), int(y + hh)), fill.tolist(), -1)
        cv2.rectangle(img, (int(x), int(y)), (int(x + ww), int(y + 18)), (fill * 0.8 + 20).astype(int).tolist(), -1)
        for k in range(rng.integers(0, 40)):  # text-ish lines
            ly = int(y + 25 + k * rng.integers(10, 18))
            if ly > y + hh: break
            lx = int(x + 8 + rng.integers(0, 40))
            col = rng.integers(0, 256, 3).tolist() if rng.random() < .3 else ((200, 200, 200) if dark else (40, 40, 40))
            cv2.line(img, (lx, ly), (int(lx + rng.integers(20, max(21, ww * .8))), ly), col, int(rng.integers(1, 4)))
        # occasionally a picture inside the window (distractor: colourful but not the game)
        if rng.random() < .3:
            pw, ph = int(ww * .4), int(hh * .4)
            pic = cv2.resize(rng.integers(0, 256, (6, 8, 3)).astype(np.uint8), (max(pw, 1), max(ph, 1)), interpolation=cv2.INTER_CUBIC)
            px, py = int(x + 10), int(y + 30)
            sub = img[max(py, 0):py + ph, max(px, 0):px + pw]
            if sub.size: sub[:] = pic[:sub.shape[0], :sub.shape[1]]
    return img

def mgba_window(rng, game, scale):
    """Window image + canvas outer-edge corners inside it."""
    gw, gh = int(round(240 * scale)), int(round(160 * scale))
    interp = cv2.INTER_NEAREST if rng.random() < .7 else cv2.INTER_LINEAR
    canvas = cv2.resize(game, (gw, gh), interpolation=interp)
    border = int(rng.integers(0, 3)) * int(rng.integers(0, max(2, gw // 30)))  # black letterbox sometimes
    title = int(rng.integers(0, 2)) * int(rng.integers(18, 40))
    menu = int(rng.integers(0, 2)) * int(rng.integers(14, 24))
    side = int(rng.integers(0, 6))
    win = np.zeros((gh + 2 * border + title + menu + side, gw + 2 * border + 2 * side, 3), np.uint8)
    win[:] = (240, 240, 240) if rng.random() < .6 else (40, 40, 40)
    y0 = title + menu
    win[y0:y0 + gh + 2 * border, side:side + gw + 2 * border] = 0
    cx, cy = side + border, y0 + border
    win[cy:cy + gh, cx:cx + gw] = canvas
    if title:
        cv2.putText(win, "mGBA - Mario Kart", (8, title - 8), cv2.FONT_HERSHEY_SIMPLEX, title / 50, (60, 60, 60), 1)
    corners = np.float32([[cx - .5, cy - .5], [cx + gw - .5, cy - .5], [cx + gw - .5, cy + gh - .5], [cx - .5, cy + gh - .5]])
    return win, corners

def camera_effects(rng, img):
    img = img.astype(np.float32)
    # exposure / contrast / gamma / colour cast (camera shots are often washed out)
    img = img * rng.uniform(.6, 1.3) + rng.uniform(-30, 60)
    img = img * rng.uniform(.85, 1.15, 3)[None, None, :]
    img = np.clip(img, 0, 255)
    g = rng.uniform(.6, 1.5)
    img = 255 * (img / 255) ** g
    # moire
    if rng.random() < P['moire_p']:
        yy, xx = np.mgrid[0:img.shape[0], 0:img.shape[1]].astype(np.float32)
        f, a = rng.uniform(*P['moire_f']), rng.uniform(*P['moire_a'])
        img *= (1 + rng.uniform(.03, P['moire_amp']) * np.sin(f * xx * np.cos(a) + f * yy * np.sin(a)))[..., None]
    # glare
    if rng.random() < .3:
        gl = np.zeros(img.shape[:2], np.float32)
        cv2.circle(gl, (int(rng.integers(0, img.shape[1])), int(rng.integers(0, img.shape[0]))), int(rng.integers(50, 300)), 1, -1)
        gl = cv2.GaussianBlur(gl, (0, 0), rng.uniform(30, 90))
        img += gl[..., None] * rng.uniform(40, 150)
    img = np.clip(img, 0, 255).astype(np.uint8)
    s = rng.uniform(0, 2.0)
    if s > .3: img = cv2.GaussianBlur(img, (0, 0), s)
    if rng.random() < .3:  # motion blur
        k = int(rng.integers(3, 9)); ker = np.zeros((k, k), np.float32); ker[k // 2] = 1 / k
        M = cv2.getRotationMatrix2D((k / 2 - .5, k / 2 - .5), rng.uniform(0, 180), 1)
        img = cv2.filter2D(img, -1, cv2.warpAffine(ker, M, (k, k)))
    img = np.clip(img.astype(np.float32) + rng.normal(0, rng.uniform(1, 8), img.shape), 0, 255).astype(np.uint8)
    q = int(rng.integers(40, 95))
    return cv2.imdecode(cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, q])[1], 1)

def pose_homography(rng, mon_w, mon_h):
    """Homography monitor pixels -> camera pixels for a pinhole camera looking at the monitor."""
    yaw, pitch = np.radians(rng.uniform(-P["yaw"], P["yaw"])), np.radians(rng.uniform(-P["pitch"], P["pitch"]))
    roll = np.radians(rng.normal(0, P["roll"]))
    cy_, sy_, cp, sp, cr, sr = np.cos(yaw), np.sin(yaw), np.cos(pitch), np.sin(pitch), np.cos(roll), np.sin(roll)
    Ry = np.array([[cy_, 0, sy_], [0, 1, 0], [-sy_, 0, cy_]])
    Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    Rz = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
    R = Rz @ Rx @ Ry
    f = W * rng.uniform(.6, 1.3)
    target = np.array([rng.uniform(-.3, .3) * mon_w, rng.uniform(-.3, .3) * mon_h, 0.0])
    dist = f * mon_w / (rng.uniform(.35, P["zoom_max"]) * W)
    t = -R @ target + np.array([0, 0, dist])
    K = np.array([[f, 0, W / 2], [0, f, H / 2], [0, 0, 1]])
    A = np.array([[1, 0, -(mon_w - 1) / 2], [0, 1, -(mon_h - 1) / 2], [0, 0, 1]])
    return K @ np.column_stack([R[:, 0], R[:, 1], t]) @ A


def make(args):
    idx, split, files, seed, prof, out = args
    global P
    P = PROFILE[prof]
    rng = np.random.default_rng(seed)
    rooms = room_photos()
    # screen (desktop) image at 1920x1080 with the mGBA window on it
    SW, SH = 1920, 1080
    screen = rand_desktop(rng, SW, SH, rooms)
    negative = rng.random() < .08
    corners_s = None
    if not negative:
        game = cv2.imread(files[rng.integers(len(files))])
        scale = rng.uniform(1.0, 6.5) if rng.random() >= P['full_height'] else SH / 160 * rng.uniform(.95, 1.0)
        win, c = mgba_window(rng, game, scale)
        if win.shape[0] > SH or win.shape[1] > SW:
            f = min(SH / win.shape[0], SW / win.shape[1]) * .99
            win = cv2.resize(win, None, fx=f, fy=f, interpolation=cv2.INTER_AREA); c = (c + .5) * f - .5
        x = int(rng.integers(0, SW - win.shape[1] + 1)); y = int(rng.integers(0, SH - win.shape[0] + 1))
        screen[y:y + win.shape[0], x:x + win.shape[1]] = win
        corners_s = c + np.float32([x, y])
    # bezel
    bez = int(rng.integers(5, 40))
    mon = cv2.copyMakeBorder(screen, bez, bez, bez, bez, cv2.BORDER_CONSTANT, value=rng.integers(0, 60, 3).tolist())
    if corners_s is not None: corners_s = corners_s + bez
    # camera image: room background + monitor seen in perspective
    for _try in range(30):
        if P.get('pose3d'):
            Hm = pose_homography(rng, mon.shape[1], mon.shape[0])
            if corners_s is not None:
                mc = np.array([[0, 0], [mon.shape[1], 0], [mon.shape[1], mon.shape[0]], [0, mon.shape[0]]], float)
                z = (Hm @ np.c_[np.vstack([corners_s, mc]), np.ones(8)].T)[2]
                if np.any(z <= 0): continue   # every point must be in front of the camera
        else:
            mw = rng.uniform(.35, 1.25 if rng.random() < .5 else P['zoom_max']) * W
            mh = mw * mon.shape[0] / mon.shape[1]
            cx, cy = rng.uniform(.25, .75) * W, rng.uniform(.25, .75) * H
            quad = np.float32([[-mw / 2, -mh / 2], [mw / 2, -mh / 2], [mw / 2, mh / 2], [-mw / 2, mh / 2]])
            yaw, pitch, roll = rng.uniform(-.35, .35), rng.uniform(-.25, .25), rng.normal(0, .05)
            if rng.random() < .03: roll += np.pi
            quad[:, 0] *= 1 - abs(yaw) * .3
            quad[[0, 3] if yaw > 0 else [1, 2], 1] *= 1 - abs(yaw) * .6
            quad[[0, 1] if pitch > 0 else [2, 3], 0] *= 1 - abs(pitch) * .6
            R = np.float32([[np.cos(roll), -np.sin(roll)], [np.sin(roll), np.cos(roll)]])
            quad = (quad @ R.T + np.float32([cx, cy])).astype(np.float32)
            src = np.float32([[-.5, -.5], [mon.shape[1] - .5, -.5], [mon.shape[1] - .5, mon.shape[0] - .5], [-.5, mon.shape[0] - .5]])
            Hm = cv2.getPerspectiveTransform(src, quad)
        if corners_s is None: break
        k = cv2.perspectiveTransform(corners_s[None], Hm)[0]
        if (k[:, 0].min() > 4 and k[:, 1].min() > 4 and k[:, 0].max() < W - 5 and k[:, 1].max() < H - 5
                and np.ptp(k[:, 0]) > 40): break
    else:
        return make((idx, split, files, seed + 7919, prof, out))
    cam = rand_desktop(rng, W, H, rooms) if rng.random() < .5 else cv2.resize(rooms[0], (W, H)) if rooms else np.zeros((H, W, 3), np.uint8)
    cam = cv2.GaussianBlur(cam, (0, 0), 2) if rng.random() < .5 else cam
    cv2.warpPerspective(mon, Hm, (W, H), dst=cam, flags=cv2.INTER_AREA, borderMode=cv2.BORDER_TRANSPARENT)
    cam = camera_effects(rng, cam)
    label = ""
    if corners_s is not None:
        k = cv2.perspectiveTransform(corners_s[None], Hm)[0]
        inside = (k[:, 0] >= 0) & (k[:, 0] < W) & (k[:, 1] >= 0) & (k[:, 1] < H)
        x0, y0 = np.clip(k.min(0), 0, [W, H]); x1, y1 = np.clip(k.max(0), 0, [W, H])
        if inside.sum() >= 3 and (x1 - x0) > 20 and (y1 - y0) > 14:
            vals = [((x0 + x1) / 2) / W, ((y0 + y1) / 2) / H, (x1 - x0) / W, (y1 - y0) / H]
            for (px, py), v in zip(k, inside):
                vals += [px / W, py / H, 2 if v else 0] if v else [0, 0, 0]
            label = "0 " + " ".join(f"{v:.6f}" if isinstance(v, float) or isinstance(v, np.floating) else str(v) for v in vals) + "\n"
    name = f"{split}_{idx:05d}"
    cv2.imwrite(str(out / "images" / split / f"{name}.jpg"), cam, [cv2.IMWRITE_JPEG_QUALITY, 92])
    (out / "labels" / split / f"{name}.txt").write_text(label)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--train", type=int, default=6000)
    ap.add_argument("--val", type=int, default=500)
    ap.add_argument("--offset", type=int, default=0, help="first sample index (to append to a dataset)")
    ap.add_argument("--profile", choices=sorted(PROFILE), default="base")
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    if a.out: OUT = Path(a.out)
    files = game_frames()
    print(len(files), "game frames")
    for s in ("train", "val"):
        (OUT / "images" / s).mkdir(parents=True, exist_ok=True); (OUT / "labels" / s).mkdir(parents=True, exist_ok=True)
    jobs = ([(a.offset + i, "train", files, 1000 + a.offset + i, a.profile, OUT) for i in range(a.train)]
            + [(a.offset + i, "val", files, 900000 + a.offset + i, a.profile, OUT) for i in range(a.val)])
    with Pool(a.workers) as p:
        for j, _ in enumerate(p.imap_unordered(make, jobs, chunksize=16)):
            if j % 1000 == 0: print(j, flush=True)
    (OUT / "data.yaml").write_text(
        f"path: {OUT.as_posix()}\ntrain: images/train\nval: images/val\nkpt_shape: [4, 3]\nflip_idx: [1, 0, 3, 2]\nnames:\n  0: game_viewport\n")
    print("done ->", OUT)
