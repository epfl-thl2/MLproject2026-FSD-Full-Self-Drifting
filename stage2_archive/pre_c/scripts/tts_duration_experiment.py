import array
import json
import math
import statistics
import subprocess
import time
import wave
from pathlib import Path

OUT = Path("/Users/anthony/Projects/University/Mario-EPFL/audio-output-aggregation-worktree/audio_v3_experiment")
OUT.mkdir(parents=True, exist_ok=True)
VOICE = "Albert"
RATES = (180, 220, 260)

SETS = {
    "three_word": {
        "STRAIGHT": "Straight",
        "LEFT": "Left",
        "RIGHT": "Right",
    },
    "full_phrase": {
        "STRAIGHT": "Accelerate",
        "LEFT": "Turn left",
        "RIGHT": "Turn right",
    },
}


def safe_filename(value: str) -> str:
    return value.lower().replace(" ", "_")


def synthesize(text: str, rate: int, path: Path) -> float:
    cmd = [
        "/usr/bin/say", "-v", VOICE, "-r", str(rate),
        "--file-format=WAVE", "--data-format=LEI16@22050",
        "-o", str(path), text,
    ]
    started = time.perf_counter()
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    elapsed = (time.perf_counter() - started) * 1000.0
    if result.returncode != 0:
        raise RuntimeError(result.stderr.decode("utf-8", "replace"))
    return elapsed


def read_wav(path: Path):
    with wave.open(str(path), "rb") as handle:
        rate = handle.getframerate()
        width = handle.getsampwidth()
        frames = handle.readframes(handle.getnframes())
    if width != 2:
        raise ValueError(f"Expected 16-bit PCM, got width={width}")
    samples = array.array("h")
    samples.frombytes(frames)
    return rate, samples


def effective_duration(rate: int, samples) -> float:
    window = max(1, int(rate * 0.010))
    rms_values = []
    for start in range(0, len(samples), window):
        chunk = samples[start:start + window]
        if not chunk:
            continue
        rms = math.sqrt(sum(sample * sample for sample in chunk) / len(chunk))
        rms_values.append(rms)
    if not rms_values:
        return 0.0

    edge = rms_values[:5] + rms_values[-5:]
    noise_floor = statistics.median(edge)
    peak = max(rms_values)
    threshold = max(noise_floor * 2.0, peak * 0.01, 30.0)
    active = [index for index, value in enumerate(rms_values) if value > threshold]
    if not active:
        return 0.0
    padding = int(rate * 0.030)
    start_sample = max(0, active[0] * window - padding)
    end_sample = min(len(samples), (active[-1] + 1) * window + padding)
    return (end_sample - start_sample) / rate


def playback_startup(path: Path, trials: int = 5) -> list[float]:
    overheads = []
    for _ in range(trials):
        started = time.perf_counter()
        process = subprocess.Popen(
            ["/usr/bin/afplay", "-v", "0", str(path)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        overheads.append((time.perf_counter() - started) * 1000.0)
        process.wait()
    return overheads


def main():
    report = {
        "voice": VOICE,
        "rates_wpm": list(RATES),
        "trim_method": {
            "window_ms": 10,
            "noise_floor": "median RMS of first/last 5 windows",
            "threshold": "max(noise_floor*2, peak_RMS*0.01, 30)",
            "padding_ms_each_side": 30,
            "note": "Conservative padding is added to avoid truncating valid phonemes.",
        },
        "startup_method": "afplay -v 0 process-launch overhead; not perceptual audio-device latency.",
        "synthesis_trials": 3,
        "startup_trials": 5,
        "items": {},
    }
    for set_name, phrases in SETS.items():
        report["items"][set_name] = {}
        for intent, text in phrases.items():
            report["items"][set_name][intent] = {}
            for rate in RATES:
                path = OUT / f"{set_name}_{safe_filename(text)}_{rate}.wav"
                synth_times = [synthesize(text, rate, path) for _ in range(3)]
                sample_rate, samples = read_wav(path)
                raw_seconds = len(samples) / sample_rate
                effective_seconds = effective_duration(sample_rate, samples)
                startup_ms = playback_startup(path)
                report["items"][set_name][intent][str(rate)] = {
                    "text": text,
                    "file": str(path),
                    "synthesis_ms_median": round(statistics.median(synth_times), 3),
                    "raw_audio_seconds": round(raw_seconds, 4),
                    "effective_audio_seconds": round(effective_seconds, 4),
                    "trimmed_silence_seconds": round(raw_seconds - effective_seconds, 4),
                    "playback_launch_ms_median": round(statistics.median(startup_ms), 3),
                }
    (OUT / "duration_measurements.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
