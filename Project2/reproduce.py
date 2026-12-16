"""Restore and verify original inputs, or train fresh models in an isolated directory."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
SL = Path("SupervisedLearning")
DATA = SL / "demonstrations"
OUTPUT = ROOT / "artifacts"
MANIFEST = json.loads((ROOT / "Report/evidence/inputs.json").read_text(encoding="utf-8"))
BUNDLE = OUTPUT / "fsd-inputs-20261216.zip"
MODELS = "https://raw.githubusercontent.com/epfl-thl2/MLproject2026-FSD-Full-Self-Drifting/7c66c5965678547d96d3202a920ccf6124ec1619/Project2/"
STAGES = (("bc_model", 30, 0), ("bc_model_v4", 20, 3), ("bc_model_v5", 10, 5),
          ("bc_model_v6", 10, 7), ("bc_model_v8", 5, 0))


def matches(name, blob):
    entry = MANIFEST[name]
    return len(blob) == entry["bytes"] and hashlib.sha256(blob).hexdigest() == entry["sha256"]


def verify(data_only=False):
    names = [k for k in MANIFEST if not data_only or k.endswith(".npz")]
    bad = [k for k in names if not (ROOT / k).is_file() or not matches(k, (ROOT / k).read_bytes())]
    if bad:
        raise SystemExit("Missing or changed input(s):\n" + "\n".join(bad))
    print(f"Verified {len(names)} files by size and SHA-256.", flush=True)


def pack():
    verify()
    OUTPUT.mkdir(exist_ok=True)
    with ZipFile(BUNDLE, "x") as store:
        for name in MANIFEST:
            store.write(ROOT / name, name)
    with ZipFile(BUNDLE) as store:
        if any(not matches(k, store.read(k)) for k in MANIFEST):
            raise SystemExit("Bundle verification failed.")
    with BUNDLE.open("rb") as f:
        print(BUNDLE, hashlib.file_digest(f, "sha256").hexdigest())


def download(url, limit):
    with urlopen(url, timeout=90) as stream:
        if not stream.geturl().startswith("https://"):
            raise SystemExit("Expected HTTPS.")
        blob = stream.read(limit + 1)
    if len(blob) > limit:
        raise SystemExit("Download exceeds expected size.")
    return blob


def install(source):
    """Only create known, hash-checked files. Never extract arbitrary archive paths."""
    with tempfile.TemporaryDirectory() as tmp:
        staging = Path(tmp)
        if source == "models":
            names = [n for n in MANIFEST if n.endswith(".pt")]
            for name in names:
                (staging / Path(name).name).write_bytes(download(MODELS + name, MANIFEST[name]["bytes"]))
        else:
            names = list(MANIFEST)
            if source.startswith("https://"):
                limit = sum(m["bytes"] for m in MANIFEST.values()) + 1024 * 1024
                archive = staging / "inputs.zip"
                archive.write_bytes(download(source, limit))
            else:
                archive = Path(source)
            with ZipFile(archive) as store:
                if sorted(store.namelist()) != sorted(names):
                    raise SystemExit("Unexpected archive contents.")
                for name in names:
                    if store.getinfo(name).file_size != MANIFEST[name]["bytes"]:
                        raise SystemExit(f"Wrong size: {name}")
                    (staging / Path(name).name).write_bytes(store.read(name))
        for name in names:
            dest = ROOT / name
            if not dest.resolve().is_relative_to(ROOT) or not matches(name, (staging / dest.name).read_bytes()):
                raise SystemExit(f"Invalid input: {name}")
            if dest.exists() and not matches(name, dest.read_bytes()):
                raise SystemExit(f"Refusing to overwrite {name}")
        for name in names:
            dest = ROOT / name
            if not dest.exists():
                dest.parent.mkdir(exist_ok=True, parents=True)
                with (staging / dest.name).open("rb") as src, dest.open("xb") as target:
                    shutil.copyfileobj(src, target)
        print(f"Installed or verified {len(names)} inputs.")


def train(dry_run, device, start):
    verify(data_only=True)
    names = sorted(k for k in MANIFEST if k.endswith(".npz"))
    if sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / DATA).glob("*.npz")) != names:
        raise SystemExit("Keep additional recordings outside the reference data directory.")
    out = OUTPUT / "retrain"
    stages = [name for name, _, _ in STAGES] + ["state_head_v2"]
    offset = stages.index(start)
    if offset and not (out / (stages[offset - 1] + ".pt")).is_file():
        raise SystemExit("Missing previous best checkpoint for " + start)
    if not dry_run:
        out.mkdir(parents=True, exist_ok=bool(offset))
        for name in stages[offset:]:
            for ext in (".pt", "_latest.pt", ".json"):
                if (out / (name + ext)).exists():
                    raise SystemExit("Refusing to overwrite " + str(out / (name + ext)))

    def run(script, *args):
        cmd = [sys.executable, "-B", str(SL / script), "--device", device, *map(str, args)]
        print(subprocess.list2cmdline(cmd), flush=True)
        if not dry_run:
            subprocess.run(cmd, cwd=ROOT, check=True)

    previous = out / (stages[offset - 1] + ".pt") if offset else None
    for name, epochs, count in STAGES[offset:]:
        target = out / (name + ".pt")
        data = [DATA / f"run_{i:02d}.npz" for i in range(1, 13)]
        data.extend(DATA / f"recovery_{i:02d}.npz" for i in range(1, count + 1))
        extra = [] if previous is None else [
            "--resume", previous, "--drop-release", "--require-accelerate",
            "--correction-repeat", 2 if count else 1]
        run("train.py", "--data", *data, "--output", target, "--epochs", epochs,
            "--batch-size", 64, "--learning-rate", 0.001 if previous is None else 0.0001,
            "--weight-decay", 0.0001, "--dropout", 0.05, "--seed", 2026, *extra)
        previous = target
    run("state_train.py", "--v8", previous, "--output", out / "state_head_v2.pt",
        "--metrics", out / "state_head_v2.json", "--epochs", 120, "--patience", 25, "--seed", 2026)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("verify")
    sub.add_parser("pack")
    sub.add_parser("install").add_argument("--source", required=True,
                                           help="Bundle path, HTTPS URL, or 'models' for weights only")
    training = sub.add_parser("train")
    training.add_argument("--dry-run", action="store_true")
    training.add_argument("--device", choices=["cpu", "cuda", "auto"], default="auto")
    training.add_argument("--from-stage", choices=[n for n, _, _ in STAGES] + ["state_head_v2"],
                          default=STAGES[0][0], help="Restart at a missing stage using its predecessor.")
    args = parser.parse_args()
    if args.action == "install":
        install(args.source)
    elif args.action == "train":
        train(args.dry_run, args.device, args.from_stage)
    elif args.action == "pack":
        pack()
    else:
        verify()
