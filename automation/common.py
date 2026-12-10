"""Shared paths, hashes, append-only registries and the simulator lock."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[1]
AUTOMATION_ROOT = ROOT / "automation"
CONFIG_DIR = AUTOMATION_ROOT / "config"
STATE_DIR = AUTOMATION_ROOT / "state"
SUPERVISED_DIR = ROOT / "Project2" / "SupervisedLearning"
if str(SUPERVISED_DIR) not in sys.path:
    sys.path.insert(0, str(SUPERVISED_DIR))

DEFAULT_RUNTIME = CONFIG_DIR / "runtime_v1.json"
DEFAULT_RULES = CONFIG_DIR / "selection_rules_v1.json"


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def resolve_path(value: str | Path) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def read_json(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_runtime(path: str | Path = DEFAULT_RUNTIME) -> dict[str, Any]:
    payload = read_json(path)
    for key in ("raw_root", "pool_root", "state_root", "simulator_lock"):
        if key in payload:
            payload[key] = str(resolve_path(payload[key]))
    return payload


def load_rules(path: str | Path = DEFAULT_RULES) -> dict[str, Any]:
    payload = read_json(path)
    payload["_rules_sha256"] = sha256_file(path)
    payload["_rules_path"] = str(Path(path).resolve())
    return payload


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_payload(payload: Any) -> str:
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":")).encode("utf-8")
    return sha256_bytes(encoded)


def write_json_atomic(path: str | Path, payload: Any) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=False) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)
    return path


def load_jsonl(path: str | Path) -> list[dict[str, Any]]:
    path = Path(path)
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def append_jsonl_unique(path: str | Path, entries: Iterable[dict[str, Any]],
                        key_field: str = "entry_id") -> int:
    """Append entries whose key is not already present; preserve prior rows."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = {row.get(key_field) for row in load_jsonl(path)}
    added = 0
    with path.open("a", encoding="utf-8") as handle:
        for entry in entries:
            key = entry.get(key_field)
            if key is None or key in existing:
                continue
            handle.write(json.dumps(entry, ensure_ascii=False, sort_keys=False) + "\n")
            existing.add(key)
            added += 1
    return added


def latest_by_key(path: str | Path, key_field: str) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for row in load_jsonl(path):
        key = row.get(key_field)
        if key is not None:
            result[str(key)] = row
    return result


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


class SimulatorLock:
    """Advisory lock for one mGBA instance with stale-entry recovery."""

    def __init__(self, path: str | Path, owner: str, purpose: str,
                 stale_seconds: float = 0.0):
        self.path = resolve_path(path)
        self.owner = owner
        self.purpose = purpose
        self.stale_seconds = stale_seconds
        self.acquired = False

    def _clear_stale(self) -> None:
        if not self.path.exists():
            return
        try:
            payload = read_json(self.path)
            pid = int(payload.get("pid", 0))
            created = float(payload.get("created_epoch", 0))
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            corrupt = self.path.with_name(
                f"{self.path.name}.corrupt-{int(time.time())}"
            )
            self.path.replace(corrupt)
            return
        age = time.time() - created if created else 0.0
        if not _pid_alive(pid) or (self.stale_seconds and age > self.stale_seconds):
            self.path.unlink()

    def acquire(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._clear_stale()
        payload = {
            "pid": os.getpid(),
            "owner": self.owner,
            "purpose": self.purpose,
            "created_at": now_iso(),
            "created_epoch": time.time(),
        }
        try:
            descriptor = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError as error:
            raise RuntimeError(
                f"mGBA is locked by another task: {self.path}. "
                "Stop the other session or remove a stale lock after checking its PID."
            ) from error
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        self.acquired = True

    def release(self) -> None:
        if not self.acquired or not self.path.exists():
            return
        try:
            payload = read_json(self.path)
        except (OSError, json.JSONDecodeError):
            return
        if payload.get("pid") == os.getpid() and payload.get("owner") == self.owner:
            self.path.unlink()
        self.acquired = False

    def __enter__(self) -> "SimulatorLock":
        self.acquire()
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.release()
