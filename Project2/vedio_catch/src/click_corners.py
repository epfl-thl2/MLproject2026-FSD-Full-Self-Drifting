"""Click the four game-canvas corners in a camera photo or video frame.

From the repository root:

    python -m Project2.vedio_catch.src.click_corners PHOTO.jpg
    python -m Project2.vedio_catch.src.click_corners SAMPLE_FOLDER
    python -m Project2.vedio_catch.src.click_corners VIDEO.mp4 --frame 120

Click the outer edge of the game canvas (where the picture meets the emulator
border) in the order the upright game shows them: top-left, top-right,
bottom-right, bottom-left.  After the fourth click a second window previews
the rectified 240x160 frame.

A magnifier in the top corner shows the photo at full resolution around the
mouse, with a crosshair where a click would land and the corners and edges
placed so far; on 5712x4284 photos the main view is ~5x downscaled and clicks
without it were 1-2 game pixels off.

Keys: u = undo, r = restart, s = save, q / Esc = quit without saving,
+ / - = magnifier zoom, arrow keys (or i j k l) = nudge the last corner by one
photo pixel.

Saving writes sN_<name>_corners.json and sN_<name>_rectified.png into
<input folder>/<name>/ (for videos <name>_f<frame>/). N is inferred from
sampleN in the input path or supplied with --sample; otherwise no prefix.
--out-dir overrides the parent of these per-capture folders.
After saving, automatically compare this capture with source.png beside the
input (or --source). If the default source.png is absent, only save the
annotation and preview. Use --no-compare to disable comparison explicitly.
For a folder, process its photos in filename order, comparing each saved photo
before opening the next. Skip the reference, generated images and subfolders.
q / Esc or closing the window stops the batch; earlier results are preserved.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np

from . import annotation, rectify

MAIN_WINDOW = "VedioCatch corners"
PREVIEW_WINDOW = "VedioCatch rectified (x3)"
SHORT_NAMES = ("TL", "TR", "BR", "BL")
GOOD, BAD, INFO = (60, 220, 60), (40, 40, 230), (0, 220, 255)
PHOTO_SUFFIXES = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}
MAGNIFIER_SIZE = 240                 # inset edge length in screen pixels
ZOOM_LEVELS = (2, 4, 8, 16)          # screen pixels per photo pixel in the inset
DEFAULT_ZOOM_INDEX = 1
# cv2.waitKeyEx codes: Windows arrows, GTK/X11 arrows, then i/j/k/l fallbacks.
NUDGE_KEYS = {
    2424832: (-1, 0), 2555904: (1, 0), 2490368: (0, -1), 2621440: (0, 1),
    65361: (-1, 0), 65363: (1, 0), 65362: (0, -1), 65364: (0, 1),
    ord("j"): (-1, 0), ord("l"): (1, 0), ord("i"): (0, -1), ord("k"): (0, 1),
}


def folder_photos(folder: Path, reference: Path) -> list[Path]:
    """List original photos only, without descending into result folders."""
    excluded = {reference.resolve(), (folder / "source.png").resolve()}
    generated = (".rectified", "_rectified", ".compare", "_compare")
    return sorted(
        (path for path in folder.iterdir()
         if path.is_file() and path.suffix.lower() in PHOTO_SUFFIXES
         and path.resolve() not in excluded
         and not path.stem.lower().endswith(generated)),
        key=lambda path: (path.name.casefold(), path.name))


def parse_size(text: str) -> tuple[int, int]:
    width, height = text.lower().split("x")
    return int(width), int(height)


def display_scale(image_size: tuple[int, int], max_display: tuple[int, int]) -> float:
    width, height = image_size
    return min(1.0, max_display[0] / width, max_display[1] / height)


def display_to_image(x: float, y: float, scale: float) -> tuple[float, float]:
    """Map a display pixel to full-resolution pixel-centre coordinates."""
    return (x + 0.5) / scale - 0.5, (y + 0.5) / scale - 0.5


def image_to_display(point, scale: float) -> tuple[int, int]:
    return (int(round((point[0] + 0.5) * scale - 0.5)),
            int(round((point[1] + 0.5) * scale - 0.5)))


def draw(base: np.ndarray, points: list, scale: float, message: str,
         color: tuple[int, int, int]) -> np.ndarray:
    canvas = base.copy()
    shown = [image_to_display(point, scale) for point in points]
    for index, point in enumerate(shown):
        if index + 1 < len(shown):
            cv2.line(canvas, point, shown[index + 1], INFO, 1, cv2.LINE_AA)
        cv2.circle(canvas, point, 5, INFO, 1, cv2.LINE_AA)
        cv2.drawMarker(canvas, point, INFO, cv2.MARKER_CROSS, 9, 1)
        cv2.putText(canvas, SHORT_NAMES[index], (point[0] + 7, point[1] - 7),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, INFO, 2, cv2.LINE_AA)
    if len(shown) == 4:
        cv2.line(canvas, shown[3], shown[0], color, 2, cv2.LINE_AA)
    cv2.rectangle(canvas, (0, 0), (canvas.shape[1], 30), (0, 0, 0), -1)
    cv2.putText(canvas, message, (8, 21), cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                color, 1, cv2.LINE_AA)
    return canvas


def magnifier(frame: np.ndarray, center: tuple[float, float], zoom: int,
              points=(), size: int = MAGNIFIER_SIZE) -> np.ndarray:
    """Full-resolution, nearest-neighbour zoom of ``frame`` around ``center``.

    Inset pixel (u, v) shows the photo pixel nearest to
    center + (u + 0.5 - size/2, v + 0.5 - size/2) / zoom, so the inset centre
    is exactly ``center``.  Corners and edges placed so far are drawn on top.
    """
    offsets = (np.arange(size, dtype=np.float64) + 0.5 - size / 2) / zoom
    # cv2.remap needs float32 maps, whatever type ``center`` arrives in.
    map_x = np.repeat((float(center[0]) + offsets)[None, :], size, axis=0).astype(np.float32)
    map_y = np.repeat((float(center[1]) + offsets)[:, None], size, axis=1).astype(np.float32)
    inset = cv2.remap(frame, map_x, map_y, cv2.INTER_NEAREST,
                      borderMode=cv2.BORDER_CONSTANT, borderValue=(48, 48, 48))
    if inset.ndim == 2:
        inset = cv2.cvtColor(inset, cv2.COLOR_GRAY2BGR)

    def to_inset(point) -> tuple[int, int]:
        # Sub-pixel drawing: cv2 shift=4 means coordinates in 1/16 pixel.
        u = (point[0] - center[0]) * zoom + size / 2 - 0.5
        v = (point[1] - center[1]) * zoom + size / 2 - 0.5
        return int(round(u * 16)), int(round(v * 16))

    shown = [to_inset(point) for point in points]
    for index, point in enumerate(shown):
        if index + 1 < len(shown):
            cv2.line(inset, point, shown[index + 1], INFO, 1, cv2.LINE_AA, shift=4)
        if index == 3:
            cv2.line(inset, point, shown[0], INFO, 1, cv2.LINE_AA, shift=4)
        cv2.circle(inset, point, 4 * 16, INFO, 1, cv2.LINE_AA, shift=4)
    middle = size // 2
    cv2.line(inset, (middle, 0), (middle, middle - 6), (255, 0, 255), 1)
    cv2.line(inset, (middle, middle + 6), (middle, size), (255, 0, 255), 1)
    cv2.line(inset, (0, middle), (middle - 6, middle), (255, 0, 255), 1)
    cv2.line(inset, (middle + 6, middle), (size, middle), (255, 0, 255), 1)
    return inset


def overlay_inset(canvas: np.ndarray, inset: np.ndarray, cursor_x: float,
                  label: str) -> None:
    """Paste ``inset`` into the top corner away from the cursor, in place."""
    size = inset.shape[0]
    top = 36
    left = canvas.shape[1] - size - 6 if cursor_x < canvas.shape[1] / 2 else 6
    if top + size + 18 > canvas.shape[0] or size + 12 > canvas.shape[1]:
        return                                      # window too small for an inset
    canvas[top:top + size, left:left + size] = inset
    cv2.rectangle(canvas, (left - 1, top - 1), (left + size, top + size), INFO, 1)
    cv2.rectangle(canvas, (left - 1, top + size), (left + size, top + size + 18), (0, 0, 0), -1)
    cv2.putText(canvas, label, (left + 4, top + size + 13), cv2.FONT_HERSHEY_SIMPLEX,
                0.4, INFO, 1, cv2.LINE_AA)


def click_corners(frame: np.ndarray,
                  max_display: tuple[int, int] = (1600, 900)) -> np.ndarray | None:
    """Show ``frame`` and return [4,2] clicked corners, or None if cancelled."""
    height, width = frame.shape[:2]
    scale = display_scale((width, height), max_display)
    base = (cv2.resize(frame, (round(width * scale), round(height * scale)),
                       interpolation=cv2.INTER_AREA)
            if scale < 1 else frame.copy())
    points: list[tuple[float, float]] = []
    # "focus" is the photo point under the magnifier: the mouse, or the last
    # corner right after a nudge.  "corners" marks a change of the corner list.
    state = {"view": True, "corners": True, "message": None, "focus": None,
             "cursor_x": 0.0, "zoom": DEFAULT_ZOOM_INDEX}
    status = {"problem": None}

    def on_mouse(event, x, y, _flags, _param):
        if event == cv2.EVENT_MOUSEMOVE:
            state["focus"], state["cursor_x"], state["view"] = (
                display_to_image(x, y, scale), x, True)
        elif event == cv2.EVENT_LBUTTONDOWN and len(points) < 4:
            points.append(display_to_image(x, y, scale))
            state["corners"], state["message"] = True, None

    cv2.namedWindow(MAIN_WINDOW, cv2.WINDOW_AUTOSIZE)
    cv2.setMouseCallback(MAIN_WINDOW, on_mouse)
    preview_open = False
    try:
        while True:
            if state["corners"]:
                status["problem"] = rectify.quad_problem(points) if len(points) == 4 else None
                if len(points) == 4 and status["problem"] is None:
                    preview = rectify.rectify_gray(frame, points)
                    cv2.imshow(PREVIEW_WINDOW, cv2.resize(
                        preview, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST))
                    preview_open = True
                elif preview_open:
                    cv2.destroyWindow(PREVIEW_WINDOW)
                    preview_open = False
                state["corners"], state["view"] = False, True

            if state["view"]:
                problem = status["problem"]
                if state["message"]:
                    message, color = state["message"], BAD
                elif len(points) < 4:
                    message = (f"click {rectify.CORNER_NAMES[len(points)]} "
                               f"({len(points) + 1}/4)   u=undo r=restart q=quit   "
                               "+/- zoom  arrows=nudge last")
                    color = INFO
                elif problem:
                    message, color = f"{problem}   u=undo r=restart", BAD
                else:
                    message, color = "OK   s=save u=undo r=restart q=quit   arrows=nudge last", GOOD
                canvas = draw(base, points, scale, message, color)
                if state["focus"] is not None:
                    zoom = ZOOM_LEVELS[state["zoom"]]
                    focus = state["focus"]
                    overlay_inset(canvas, magnifier(frame, focus, zoom, points),
                                  state["cursor_x"],
                                  f"x{zoom}  ({focus[0]:.0f}, {focus[1]:.0f})")
                cv2.imshow(MAIN_WINDOW, canvas)
                state["view"] = False

            code = cv2.waitKeyEx(20)
            if cv2.getWindowProperty(MAIN_WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                return None
            if code == -1:
                continue
            if code in NUDGE_KEYS and points:
                dx, dy = NUDGE_KEYS[code]
                points[-1] = (points[-1][0] + dx, points[-1][1] + dy)
                state["focus"] = points[-1]
                state["corners"], state["message"] = True, None
                continue
            key = code & 0xFF
            if key in (ord("q"), 27):
                return None
            if key in (ord("+"), ord("=")):
                state["zoom"] = min(state["zoom"] + 1, len(ZOOM_LEVELS) - 1)
                state["view"] = True
            elif key in (ord("-"), ord("_")):
                state["zoom"] = max(state["zoom"] - 1, 0)
                state["view"] = True
            elif key == ord("u") and points:
                points.pop()
                state["corners"], state["message"] = True, None
            elif key == ord("r"):
                points.clear()
                state["corners"], state["message"] = True, None
            elif key == ord("s"):
                if len(points) == 4 and rectify.quad_problem(points) is None:
                    return rectify.as_corners(points)
                state["view"], state["message"] = True, "cannot save: need 4 valid corners"
    finally:
        cv2.destroyAllWindows()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("input", help="sample folder, camera photo, or video")
    parser.add_argument("--frame", type=int, default=None,
                        help="video frame index (default 0); ignored for photos")
    parser.add_argument("--out-dir", default=None,
                        help="parent of per-image output folders (default: input folder)")
    parser.add_argument("--sample", type=int, default=None,
                        help="sample number (default: infer from sampleN in input path)")
    parser.add_argument("--source", default=None,
                        help="reference screenshot (default: source.png in the sample/photo folder)")
    parser.add_argument("--no-compare", action="store_true",
                        help="save corners and rectified preview only")
    parser.add_argument("--refine", action="store_true",
                        help="in the comparison, ECC-align the corners to the source first")
    parser.add_argument("--checkpoint", default=None,
                        help="V8 checkpoint for comparison (default: bc_model_v8.pt)")
    parser.add_argument("--device", default="cpu",
                        help="device for V8 comparison (default: cpu)")
    parser.add_argument("--max-display", type=parse_size, default=(1600, 900),
                        help="largest on-screen size, WxH (default 1600x900)")
    return parser


def process_capture(source: Path, args: argparse.Namespace) -> int:
    """Annotate, save and compare one capture before returning to the batch."""
    frame = annotation.load_frame(source, args.frame)
    height, width = frame.shape[:2]
    print(f"Loaded {source} ({width}x{height})", flush=True)

    corners = click_corners(frame, args.max_display)
    if corners is None:
        print("Stopped; current image not saved. Earlier results are preserved.", flush=True)
        return 1

    frame_index = args.frame if annotation.is_video(source) else None
    out_dir, stem = annotation.output_layout(source, frame_index, args.out_dir, args.sample)
    json_path = annotation.save_annotation(
        out_dir / f"{stem}_corners.json", source, frame_index, (width, height), corners)
    png_path = annotation.write_image(
        out_dir / f"{stem}_rectified.png", rectify.rectify_gray(frame, corners))
    canvas_w, canvas_h = rectify.canvas_size(corners)
    print(f"Canvas in camera: {canvas_w:.0f}x{canvas_h:.0f} px "
          f"({canvas_h / rectify.OUT_H:.2f} camera px per game px)", flush=True)
    print(f"Saved {json_path}", flush=True)
    print(f"Saved {png_path}", flush=True)
    if args.no_compare:
        return 0

    reference = Path(args.source) if args.source else source.parent / "source.png"
    if not reference.is_file():
        print(f"Comparison not run: reference screenshot not found: {reference}. "
              "Corners and rectified preview are saved. Use --source to specify a screenshot.",
              flush=True)
        return 1 if args.source else 0

    print(f"Comparing this capture with {reference} ...", flush=True)
    try:
        from . import compare_v8

        return compare_v8.run_comparison(
            reference, [json_path],
            checkpoint=args.checkpoint or compare_v8.DEFAULT_CHECKPOINT,
            device=args.device, out_dir=args.out_dir, sample=args.sample,
            refine=args.refine)
    except (Exception, SystemExit) as error:
        print(f"Comparison failed: {error}\n"
              f"Corners and rectified preview are saved in {out_dir}; "
              "you can retry with compare_v8 without clicking again.", flush=True)
        return 1


def main() -> int:
    args = build_parser().parse_args()
    source = Path(args.input)
    if source.is_dir():
        reference = Path(args.source) if args.source else source / "source.png"
        photos = folder_photos(source, reference)
        if not photos:
            print(f"No camera photos found in {source}.", flush=True)
            return 1
        print(f"Found {len(photos)} photos. Save each with s to compare and continue; "
              "q / Esc stops the batch.", flush=True)
        for index, photo in enumerate(photos, start=1):
            print(f"\n[{index}/{len(photos)}] {photo.name}", flush=True)
            result = process_capture(photo, args)
            if result != 0:
                print("Batch stopped. Previously saved results are preserved.", flush=True)
                return result
        print(f"Finished processing {len(photos)} photos.", flush=True)
        return 0
    return process_capture(source, args)


if __name__ == "__main__":
    raise SystemExit(main())
