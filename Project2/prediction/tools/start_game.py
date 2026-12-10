"""Find the project emulator/ROM, check ROM identity, and launch the game."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
PROJECT = ROOT / "Project2"
ROM_NAME = "Mario Kart - Super Circuit (USA).gba"


def existing_path(explicit, candidates, label):
    if explicit:
        selected = Path(explicit).expanduser().resolve()
        if selected.is_file():
            return selected
        raise ValueError(f"{label} not found: {selected}")
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise ValueError(f"{label} not found. Checked: " + ", ".join(map(str, candidates)))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path)
    parser.add_argument("--emulator", type=Path, help="mGBA.exe, not an installer")
    parser.add_argument("--scale", type=int, choices=range(1, 9), default=4,
                        help="Window scale from 1 to 8 (default: 4, 960x640 game area)")
    parser.add_argument("--check", action="store_true", help="Validate paths and ROM SHA-1 without launching")
    args = parser.parse_args(argv)
    try:
        rom = existing_path(args.rom, [PROJECT / "emulator" / ROM_NAME,
                                      ROOT / "emulator" / ROM_NAME, PROJECT / ROM_NAME], "ROM")
        emulator = existing_path(args.emulator, [PROJECT / "emulator" / "mGBA.exe",
                                                ROOT / "emulator" / "mGBA.exe",
                                                PROJECT / "Mario_install" / "mGBA.exe"], "mGBA")
        expected = (PROJECT / "Reference/MarioKartSuperCircuit-GbAdvance/rom.sha").read_text().strip().lower()
        actual = hashlib.sha1(rom.read_bytes()).hexdigest()
        if actual != expected:
            raise ValueError(f"ROM SHA-1 mismatch: expected {expected}, got {actual}")
        if "installer" in emulator.name.lower():
            raise ValueError("Use the installed mGBA.exe, not the installer executable")
        command = [str(emulator), "--scale", str(args.scale),
                   "-C", "fullscreen=0", "-C", "lockAspectRatio=1",
                   "-C", "pauseOnFocusLost=0", "-C", "pauseOnMinimize=0", str(rom)]
        result = dict(emulator=str(emulator), rom=str(rom), sha1=actual, sha1_matches=True,
                      fullscreen=False, window_scale=args.scale)
        if not args.check:
            process = subprocess.Popen(command, cwd=emulator.parent)
            result["pid"] = process.pid
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
