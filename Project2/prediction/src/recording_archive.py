"""Portable recording provenance, native RGB fingerprints and file integrity."""

from datetime import datetime, timezone
import ctypes
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import shutil
import sys
import zlib

from PIL import Image

from Project2.prediction.tools import start_game
from Project2.SupervisedLearning.src import common


def sha256(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def local_path(root, relative):
    root = Path(root).resolve()
    result = (root / relative).resolve()
    if not result.is_relative_to(root):
        raise ValueError(f"Archive path escapes recording directory: {relative}")
    return result


def image_evidence(path):
    with Image.open(path) as image:
        image.load()
        if image.size != (240, 160) or image.format != "PNG":
            raise ValueError(f"Expected native 240x160 PNG: {path}")
        rgb = image.convert("RGB")
        return dict(file_sha256=sha256(path), rgb_sha256=hashlib.sha256(rgb.tobytes()).hexdigest(),
                    shape=[160, 240, 3], dtype="uint8", png_mode=image.mode)


def windows_file_version(path):
    """Read the executable's fixed version resource without launching the GUI."""
    if os.name != "nt":
        return None
    api = ctypes.WinDLL("version", use_last_error=True)
    api.GetFileVersionInfoSizeW.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_uint32)]
    api.GetFileVersionInfoSizeW.restype = ctypes.c_uint32
    api.GetFileVersionInfoW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
    api.VerQueryValueW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_uint32)]
    unused = ctypes.c_uint32()
    size = api.GetFileVersionInfoSizeW(str(path), ctypes.byref(unused))
    if not size:
        return None
    buffer = ctypes.create_string_buffer(size)
    if not api.GetFileVersionInfoW(str(path), 0, size, buffer):
        return None
    pointer, length = ctypes.c_void_p(), ctypes.c_uint32()
    if not api.VerQueryValueW(buffer, "\\", ctypes.byref(pointer), ctypes.byref(length)) or length.value < 16:
        return None
    values = ctypes.cast(pointer, ctypes.POINTER(ctypes.c_uint32))
    if values[0] != 0xFEEF04BD:
        return None
    return ".".join(map(str, (values[2] >> 16, values[2] & 65535, values[3] >> 16, values[3] & 65535)))


def runtime_provenance(rom=None, emulator=None):
    project, root = start_game.PROJECT, start_game.ROOT
    rom = start_game.existing_path(rom, [project / "emulator" / start_game.ROM_NAME,
                                         root / "emulator" / start_game.ROM_NAME,
                                         project / start_game.ROM_NAME], "ROM")
    emulator = start_game.existing_path(emulator, [project / "emulator/mGBA.exe",
                                                   root / "emulator/mGBA.exe",
                                                   project / "Mario_install/mGBA.exe"], "mGBA")
    data = rom.read_bytes()
    digest = hashlib.sha1(data).hexdigest()
    expected = (project / "Reference/MarioKartSuperCircuit-GbAdvance/rom.sha").read_text().strip().lower()
    if digest != expected:
        raise ValueError("ROM SHA-1 does not match the project's USA ROM")
    return dict(rom=dict(path=str(rom), sha1=digest, sha256=hashlib.sha256(data).hexdigest(),
                         crc32=f"{zlib.crc32(data):08x}", bytes=len(data)),
                emulator=dict(path=str(emulator), sha256=sha256(emulator), file_version=windows_file_version(emulator),
                              version_note="Binary hash identifies the configured executable; the running process is not attested"))


def save_provenance(output, runtime=None):
    root = start_game.ROOT
    directory = Path(output) / "provenance"
    directory.mkdir()
    # Keep the precise parser/memory map and capture code alongside the data.
    sources = [Path(__file__), Path(__file__).with_name("lap_recorder.py"),
               Path(__file__).with_name("lap_recorder.lua"), Path(__file__).with_name("branch_probe.py"),
               Path(__file__).with_name("race_telemetry.py"),
               Path(common.__file__), Path(common.observation.__file__), Path(common.rl_config.__file__),
               root / "Project2/prediction/environment.yml"]
    for source in sources:
        destination = directory / "source" / source.relative_to(root)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    config_copies = []
    if runtime:
        executable = Path(runtime["emulator"]["path"])
        config_candidates = [executable.parent / name for name in ("config.ini", "portable.ini", "qt.ini")]
        if os.environ.get("APPDATA"):
            config_candidates.append(Path(os.environ["APPDATA"]) / "mGBA/config.ini")
        for i, source in enumerate(config_candidates):
            if source.is_file():
                destination = directory / f"emulator_config_{i}_{source.name}"
                shutil.copyfile(source, destination)
                config_copies.append(dict(original_path=str(source), archive_path=destination.name))
    metadata = dict(created_at_utc=datetime.now(timezone.utc).isoformat(), python=sys.version,
                    python_executable=sys.executable, platform=platform.platform(),
                    packages={name: version(name) for name in ("numpy", "Pillow")},
                    configured_runtime=runtime or {}, emulator_config_snapshots=config_copies, audio_recorded=False,
                    limitations=["Telemetry covers the documented memory fields, not every RAM address",
                                 "World coordinates/velocity vector are not decoded",
                                 "Raw PNGs and periodic full savestates are retained; preview GIF is derived"])
    common.write_json(directory / "environment.json", metadata)
    return metadata


def seal_archive(output):
    """Fingerprint original files only; later selections and replay runs are derivatives."""
    output = Path(output)
    files = {}
    for directory in ("frames", "states", "provenance"):
        for path in sorted((output / directory).rglob("*")):
            if path.is_file():
                files[path.relative_to(output).as_posix()] = dict(sha256=sha256(path), bytes=path.stat().st_size)
    for name in ("recording.json", "record_lap.lua", "trace.jsonl", "raw_stream.jsonl", "lap_report.json", "anchors_all.json"):
        path = output / name
        if path.is_file():
            files[name] = dict(sha256=sha256(path), bytes=path.stat().st_size)
    result = dict(format="recording_integrity_v1", files=files,
                  total_bytes=sum(row["bytes"] for row in files.values()),
                  note="Detects accidental changes; not a signed authenticity proof. Derived previews/selections are excluded.")
    common.write_json(output / "integrity.json", result)
    return result


def verify_archive(output):
    output = Path(output).resolve()
    manifest = json.loads((output / "integrity.json").read_text(encoding="utf-8"))
    failures = []
    for name, row in manifest["files"].items():
        path = local_path(output, name)
        if not path.is_file() or path.stat().st_size != row["bytes"] or sha256(path) != row["sha256"]:
            failures.append(name)
    return dict(passed=not failures, checked_files=len(manifest["files"]), failures=failures)


def effective_lap_report(output):
    """Use a later validation bound to this immutable archive, if one exists."""
    output = Path(output)
    pointer = output / "validation.json"
    if not pointer.exists():
        return json.loads((output / "lap_report.json").read_text(encoding="utf-8"))
    validation = json.loads(pointer.read_text(encoding="utf-8"))
    if validation["source_integrity_sha256"] != sha256(output / "integrity.json"):
        raise ValueError("Revalidation belongs to a different archive integrity manifest")
    path = local_path(output, validation["report_path"])
    if sha256(path) != validation["report_sha256"]:
        raise ValueError("Revalidation report changed or is missing")
    return json.loads(path.read_text(encoding="utf-8"))["report"]


def write_viewer(output, complete):
    output = Path(output)
    frames = []
    trace = output / "trace.jsonl"
    if trace.is_file():
        for line in trace.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if row["type"] == "done":
                row = row["snapshot"]
            elif row["type"] != "frame":
                continue
            telemetry = row["telemetry"]
            frames.append(dict(frame=row["frame"], image_path=row["image_path"], reads=row["reads"],
                               lap=telemetry["lap"], cp=telemetry["cp"], speed=telemetry["speed"]))
    template = Path(__file__).with_name("recording_viewer.html").read_text(encoding="utf-8")
    payload = json.dumps(dict(fps=common.FPS, complete=complete, frames=frames), ensure_ascii=False).replace("</", "<\\/")
    (output / "viewer.html").write_text(template.replace("@DATA@", payload), encoding="utf-8")
