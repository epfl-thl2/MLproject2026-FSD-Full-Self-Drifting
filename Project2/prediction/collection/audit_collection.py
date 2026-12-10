"""Read-only archive/branch checks; writes a separate diagnostic report."""
import argparse
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from Project2.prediction.src import recording_archive
from Project2.prediction.src.future_dataset import compare_runs


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def lines(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]


def counts(values):
    return dict(sorted(Counter(values).items()))


def lap_audit(path):
    trace = lines(path / 'trace.jsonl')
    frames = [row for row in trace if row['type'] == 'frame']
    done = [row['snapshot'] for row in trace if row['type'] == 'done']
    snapshots = frames + done
    ids = [row['frame'] for row in snapshots]
    decisions = lines(path / 'provenance/v8_decisions.jsonl')
    during = [row for row in decisions if ids[0] <= row['frame_before'] < ids[-1]]
    anchors = read(path / 'anchors_all.json')['anchors']
    hashes = [row['image_evidence']['rgb_sha256'] for row in snapshots]
    return dict(
        source=str(path), integrity=recording_archive.verify_archive(path),
        lap_report=read(path / 'lap_report.json'),
        snapshot_count=len(snapshots), first_frame=ids[0], last_frame=ids[-1],
        contiguous_frames=ids == list(range(ids[0], ids[-1] + 1)),
        duplicate_frame_ids=len(ids) - len(set(ids)),
        missing_reads=sum(not row.get('reads') for row in snapshots),
        key_read_mismatches=sum(any(r['mask'] != row['keys'] for r in row.get('reads', [])) for row in snapshots),
        read_frame_offsets=counts(r['frame'] - row['frame'] for row in snapshots for r in row.get('reads', [])),
        keys_by_frame=counts(row['keys'] for row in snapshots),
        course_ids=counts(row['telemetry']['course_id'] for row in snapshots),
        terrain_raw=counts(row['telemetry']['terrainType'] for row in snapshots),
        wrong_way_raw=counts(row['telemetry']['isGoingBackwards'] for row in snapshots),
        speed_raw_quantiles=dict(zip(('min', 'p25', 'median', 'p75', 'max'),
                                    np.quantile([row['telemetry']['speed'] for row in snapshots], [0, .25, .5, .75, 1]).tolist())),
        unique_rgb_images=len(set(hashes)), adjacent_identical_rgb=sum(a == b for a, b in zip(hashes, hashes[1:])),
        anchor_count=len(anchors), unique_anchor_states=len({row['state_sha256'] for row in anchors}),
        requested_masks_during_lap=counts(row['requested_mask'] for row in during),
        executed_masks_during_lap=counts(row['executed_mask'] for row in during),
        limiter_overrides_during_lap=sum(row['limiter_override'] for row in during),
        step_frame_deltas_during_lap=counts(row['frame_after'] - row['frame_before'] for row in during),
        step_frame_deltas_before_lap=counts(row['frame_after'] - row['frame_before'] for row in decisions if row['frame_before'] < ids[0]),
        caveats=['Terrain and wrong-way fields are uncalibrated raw telemetry, not validated event labels.',
                 'Frame continuity does not establish that model decisions arrived at every intended interval.',
                 'A complete lap may include mistakes and recovery. No training readiness is granted.'])


def without_generation(value):
    if isinstance(value, dict):
        return {k: without_generation(v) for k, v in value.items() if k != 'generation'}
    if isinstance(value, list):
        return [without_generation(v) for v in value]
    return value


def branch_audit(normal, slow):
    result = compare_runs(normal, slow)
    details = []
    for source in sorted((normal / 'raw').glob('*/*_raw.json')):
        a, b = read(source), read(slow / source.relative_to(normal))
        if a.get('type') != 'pair':
            continue
        updates, start, horizon, mask = a['updates'], a['anchor_frame'], a['horizon'], a['requested_mask']
        details.append(dict(anchor_id=a['anchor_id'], branch_id=a['branch_id'],
                            raw_identical_ignoring_generation=without_generation(a) == without_generation(b),
                            exact_horizon_frames=[r['frame'] for r in updates] == list(range(start + 1, start + horizon + 1)),
                            target_frame_correct=a['target']['frame'] == start + horizon,
                            all_reads_match_requested_mask=all(r.get('reads') and all(x['mask'] == mask for x in r['reads']) for r in updates),
                            all_updates_match_requested_mask=all(r['keys'] == mask for r in updates),
                            read_frame_offsets=counts(x['frame'] - r['frame'] for r in updates for x in r['reads']),
                            updates=len(updates)))
    result['raw_checks'] = details
    result['raw_checks_passed'] = bool(details) and all(all(d[k] for k in (
        'raw_identical_ignoring_generation', 'exact_horizon_frames', 'target_frame_correct',
        'all_reads_match_requested_mask', 'all_updates_match_requested_mask')) for d in details)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--laps', nargs='+', type=Path, required=True)
    parser.add_argument('--branch-runs', nargs=2, type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = dict(executed_at_utc=datetime.now(timezone.utc).isoformat(), laps=[lap_audit(p) for p in args.laps])
    if args.branch_runs:
        report['delay_audit'] = branch_audit(*args.branch_runs)
    images = [{row['image_evidence']['rgb_sha256'] for row in lines(p / 'trace.jsonl') if row['type'] == 'frame'} for p in args.laps]
    report['cross_lap_exact_rgb_overlap'] = [dict(first=str(args.laps[i]), second=str(args.laps[j]),
        shared=len(images[i] & images[j]), first_unique=len(images[i]), second_unique=len(images[j]))
        for i in range(len(images)) for j in range(i + 1, len(images))]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
