"""Record a fresh race driven by frozen v8; bootstrap resets to game boot.

Run the printed bootstrap once in mGBA. --auto-menu selects the fresh-boot
Mario GP / 50cc / Mario / Peach Circuit route without further menu input.
Driving starts automatically at the race start; the archive records one full lap.
This is policy-generated data, never labelled as a human demonstration.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import argparse
import json
import shutil
import socket
import threading
import time

import torch
from Project2.SupervisedLearning.src import common, model, steering
from Project2.prediction.src import lap_recorder, recording_archive as archive
from Project2.prediction.src import race_telemetry
from Project2.prediction.src.branch_probe import lua_literal


def run(args):
    torch.set_num_threads(4)
    output = args.output.resolve()
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    network, masks, payload = model.load_checkpoint(args.checkpoint, device)
    if set(masks) != {1, 17, 33} or payload.get('normalization') != 'uint8_div_255':
        raise ValueError('Expected frozen v8 with three driving classes')
    source = dict(kind='frozen_v8', checkpoint=str(args.checkpoint.resolve()),
                  auto_menu=args.auto_menu, telemetry_schema=race_telemetry.SCHEMA,
                  sha256=archive.sha256(args.checkpoint), split=args.split,
                  origin='bootstrap emulator reset to boot; no savestate restore; new game menu selection',
                  human_demonstration=False, decision_frames=int(payload['decision_frames']),
                  max_steer_seconds=args.max_steer_seconds)
    runtime = output / 'control'
    reader = race_telemetry.RaceReader(host='127.0.0.1', port=0, screenshot_path=runtime / 'current.png')
    reader.start()
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        listener.bind(('127.0.0.1', 0))
        listener.listen(1)
        manifest = lap_recorder.prepare_recording(output, args.race_id, port=listener.getsockname()[1],
                                                 runtime=archive.runtime_provenance(), control_source=source)
        runtime.mkdir()
    except Exception:
        listener.close()
        reader.close()
        raise
    driver_lua = common.observation.write_lua_bridge(path=runtime / 'driver.lua', host='127.0.0.1', port=reader.port,
                                                    state_path=runtime / 'unused.state', screenshot_path=runtime / 'current.png',
                                                    fields=race_telemetry.MEMORY_FIELDS)
    # Reset is queued by the Qt console. Install sockets/callbacks on the first
    # subsequent frame, after the reset has actually run, not in the same console call.
    bootstrap = output / 'bootstrap.lua'
    bootstrap.write_text('if MKSC_menu then MKSC_menu.stop() end\nif MKSC_lap then MKSC_lap.stop() end\nif MKSC_probe then MKSC_probe.stop() end\n'
                         'if MKSC_reader then MKSC_reader.stop() end\nif MKSC_replay then MKSC_replay.stop() end\n'
                         'emu:reset()\nlocal init\ninit = callbacks:add("frame", function()\n'
                         'callbacks:remove(init)\n'
                         + f'dofile({lua_literal(driver_lua.as_posix())})\n'
                         + f'dofile({lua_literal((output / "record_lap.lua").as_posix())})\n', encoding='utf-8')
    if args.auto_menu:
        menu_script = Path(__file__).parent.parent / 'src' / 'peach_menu.lua'
        (runtime / 'peach_menu.lua').write_text(menu_script.read_text(encoding='utf-8').replace(
            '@OUTPUT@', lua_literal(runtime.as_posix())), encoding='utf-8')
        with bootstrap.open('a', encoding='utf-8') as handle:
            handle.write(f'dofile({lua_literal((runtime / "peach_menu.lua").as_posix())})\n')
        shutil.copy2(menu_script, output / 'provenance' / menu_script.name)
    with bootstrap.open('a', encoding='utf-8') as handle:
        handle.write('end)\n')
    for path in (Path(__file__), bootstrap, driver_lua, Path(model.__file__), Path(steering.__file__)):
        shutil.copy2(path, output / 'provenance' / path.name)
    result = {}
    stop_event = threading.Event()
    def receive():
        try: result['report'] = lap_recorder.record(manifest, output, args.connect_timeout, 120, listener=listener, stop_event=stop_event)
        except Exception as error: result['error'] = repr(error)
    thread = threading.Thread(target=receive, daemon=True)
    thread.start()
    print(f'\nLOAD ONLY THIS SCRIPT (resets to boot): dofile({lua_literal(bootstrap.as_posix())})', flush=True)
    print('Resume emulation; menus run automatically. Do not press game keys.' if args.auto_menu else
          'Select Single Player > Grand Prix > Peach Circuit. v8 starts at the race start.', flush=True)
    log = output / 'provenance' / 'v8_decisions.jsonl'
    limiter = steering.SteeringLimiter.from_class_masks(masks, args.max_steer_seconds)
    failure, decisions = None, 0
    last_waiting_state, next_waiting_log = None, 0.0
    try:
        reader.wait_for_mgba(timeout=args.connect_timeout)
        print('Driver connected; waiting for a new Peach Circuit race.', flush=True)
        # Loading Lua while the emulator is paused connects TCP immediately,
        # but READ cannot be answered until frame callbacks resume.
        reader.client.settimeout(args.connect_timeout)
        deadline = time.monotonic() + args.max_seconds
        started = False
        with log.open('w', encoding='utf-8', buffering=1) as handle:
            while thread.is_alive() and time.monotonic() < deadline:
                state = reader.read()
                reader.client.settimeout(reader.timeout)
                if not started:
                    if not race_telemetry.is_peach(state) or not race_telemetry.is_active_race(state):
                        last_waiting_state = {key: state.get(key) for key in
                                              ('frame', 'game_code', 'track', 'course_id', 'scene_main', 'race_state', 'lap', 'lap_counter', 'cp')}
                        if time.monotonic() >= next_waiting_log:
                            print('Waiting for course_id=4, scene_main=race_main, lap=-1..2; observed: '
                                  + json.dumps(last_waiting_state), flush=True)
                            common.write_json(output / 'provenance' / 'startup_diagnostic.json', dict(
                                expected=dict(course_id=4, scene_main=race_telemetry.RACE_MAIN, lap=[-1, 0, 1, 2]),
                                observed=last_waiting_state,
                                raw={key: state.get('raw', {}).get(key, b'').hex()
                                     for key in ('track', 'course_id', 'scene_main', 'race_state', 'lap', 'lap_counter', 'cp')}))
                            next_waiting_log = time.monotonic() + 10
                        time.sleep(.1)
                        continue
                    started = True
                    print('v8 driving; do not press game keys.', flush=True)
                observation = common.capture_observation(reader)
                state = reader.read()
                choice = int(model.logits_on_frames(network, observation).argmax(1).item())
                requested = int(masks[choice])
                mask, overridden = limiter.apply(requested, state['frame'])
                before, after = reader.step_keys(mask, int(payload['decision_frames']), start_frame=state['frame'])
                decisions += 1
                handle.write(json.dumps(dict(decision=decisions, frame_before=before, frame_after=after['frame'],
                                             requested_mask=requested, executed_mask=mask, limiter_override=overridden,
                                             lap=after.get('lap'), cp=after.get('cp'), speed_raw=after.get('speed'))) + '\n')
                if decisions % 100 == 0:
                    print(f"v8 decisions={decisions} lap={after.get('lap')} cp={after.get('cp')} speed={after.get('speed')}", flush=True)
            if thread.is_alive(): failure = 'automatic driving time limit; inspect partial archive'
    except (OSError, RuntimeError, ValueError, KeyboardInterrupt) as error:
        failure = str(error) or type(error).__name__
    finally:
        reader.close()
        stop_event.set()
    thread.join(timeout=5)
    if thread.is_alive():
        print('Recorder is still waiting for frames; archive is incomplete. Stop/reload the Lua recorder before retrying.', flush=True)
        return 1
    complete = result.get('report', {}).get('complete_lap', False)
    if not complete and not failure:
        failure = '; '.join(result.get('report', {}).get('reasons', [])) or 'incomplete lap'
    summary = dict(decisions=decisions, failure=failure or result.get('error'), complete_lap=complete,
                   last_waiting_state=last_waiting_state, source=source)
    common.write_json(output / 'provenance' / 'autodrive_summary.json', summary)
    archive.seal_archive(output)
    if complete:
        anchors = json.loads((output / 'anchors_all.json').read_text(encoding='utf-8'))
        for anchor in anchors['anchors']:
            anchor['split'] = args.split
        anchors['source_recording'] = str(output)
        anchors['split_note'] = 'Whole fresh race assigned before collection, not relabelled from training data.'
        common.write_json(output / ('anchors_' + args.split + '.json'), anchors)
    print(json.dumps(summary, indent=2), flush=True)
    return 0 if complete and not failure else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--race-id', required=True)
    parser.add_argument('--split', choices=('train', 'val', 'test'), required=True)
    parser.add_argument('--checkpoint', type=Path, default=Path(__file__).resolve().parents[2] / 'SupervisedLearning/checkpoints/bc_model_v8.pt')
    parser.add_argument('--max-steer-seconds', type=float, default=.3)
    parser.add_argument('--auto-menu', action='store_true', help='Bounded fresh-boot menu inputs for Mario GP / 50cc / Mario / Peach Circuit')
    parser.add_argument('--connect-timeout', type=float, default=600)
    parser.add_argument('--max-seconds', type=float, default=600)
    args = parser.parse_args()
    if not 0 < args.connect_timeout <= 600 or not 0 < args.max_seconds <= 1800 or args.max_steer_seconds < 0:
        parser.error('connect-timeout: (0,600]; max-seconds: (0,1800]; max-steer-seconds >= 0')
    try: return run(args)
    except (ValueError, OSError) as error: parser.error(str(error))


if __name__ == '__main__':
    raise SystemExit(main())
