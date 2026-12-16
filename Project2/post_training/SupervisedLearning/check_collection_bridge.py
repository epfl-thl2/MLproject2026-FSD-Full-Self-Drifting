"""Live, bounded Stage 2 transport check; never saves to the source state."""
import argparse
import json
import tempfile
import time
from pathlib import Path

from src import common, stage2_manifest, evaluation


def sample_window(reader, seconds=0.7):
    first = reader.read()
    time.sleep(seconds)
    last = reader.read()
    if last['frame'] <= first['frame']:
        raise RuntimeError('Lua frame callbacks stopped')
    return first, last


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--existing-port', type=int)
    parser.add_argument('--socket-lifetime-check', action='store_true',
                        help='Run 20 forced-GC socket checks before connecting')
    args = parser.parse_args()
    source = common.CHECKPOINT_DIR / "mgba_start.ss0"
    before_hash = stage2_manifest.sha256_file(source)
    directory = Path(tempfile.mkdtemp(prefix="stage2_bridge_", dir=common.TMP_DIR))
    report = {
        "source": str(source),
        "source_sha256": before_hash,
        "checks": [],
        "pause_implementation": "common.pause_game / common.resume_game",
        "socket_lifetime_check_requested": args.socket_lifetime_check,
    }
    reader = None
    try:
        if args.existing_port:
            reader = common.MacFixedFrameReader(
                port=args.existing_port, screenshot_path=common.SCREENSHOT_PATH,
            )
            reader.wait_for_mgba(timeout=10)
            first = common.load_start_state(reader)
        else:
            reader = common.open_bridge(
                state_path=directory / "retry.state", port=0,
                initial_state_path=source, auto_load_lua=False, connect_timeout=600,
                lua_path=directory / "reader.lua",
                socket_lifetime_check=args.socket_lifetime_check,
            )
            first = reader.read()
        if not common.is_valid_start_state(first):
            raise RuntimeError(f"Unexpected starting lap: {first}")
        for attempt in range(3):
            if attempt:
                first = common.load_start_state(reader)
                if not common.is_valid_start_state(first) or abs(first['time'] - initial_time) > 100:
                    raise RuntimeError('Retry did not restore the starting race time/lap')
            else:
                initial_time = first['time']
            print(f"START {attempt}: frame={first['frame']} lap={first['lap']} time={first['time']}", flush=True)
            running = sample_window(reader)
            if running[1]['time'] <= running[0]['time']:
                raise RuntimeError('Race timer was not advancing before pause')
            # Exactly the helpers collect.py uses: race timer must freeze while
            # Lua keeps answering, and must advance again after the resume.
            paused = common.pause_game(reader)
            reader.read_screenshot()
            (directory / f'pause_{attempt}.png').write_bytes(common.SCREENSHOT_PATH.read_bytes())
            resumed = common.resume_game(reader, paused_time=paused[-1]['time'])
            report["checks"].append({
                "attempt": attempt, "start": first, "running": running,
                "paused": paused, "resumed": resumed,
                "session_token": getattr(reader, "session_token", None),
            })
            print(f"PASS {attempt + 1}/3: race paused, Lua stayed responsive, race resumed", flush=True)
        report["passed"] = True
    except Exception as error:
        report.update(passed=False, error=f"{type(error).__name__}: {error}")
        print(report["error"], flush=True)
    finally:
        if reader is not None:
            reader.close()
        report["source_unchanged"] = stage2_manifest.sha256_file(source) == before_hash
        (directory / "report.json").write_text(
            json.dumps(evaluation.json_ready(report), indent=2,
                       default=lambda value: value.hex() if isinstance(value, bytes) else str(value)),
            encoding="utf-8",
        )
        print(f"Report: {directory / 'report.json'}", flush=True)
    return 0 if report.get("passed") and report["source_unchanged"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
