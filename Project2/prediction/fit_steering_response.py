"""Fit a delayed angular acceleration/coast-decay model to controlled probes."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import numpy as np
from scipy.optimize import least_squares
from Project2.prediction.src.recording_archive import sha256


def simulate(frames,direction,a,drag,delay):
    rate=0.;angle=0.;result=[0.]
    for t in range(48):
        command=direction if 0<=t-delay<frames else 0
        rate=rate+a*command if command else np.sign(rate)*max(0.,abs(rate)-drag)
        angle+=rate;result.append(angle)
    return np.array(result)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--calibration',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Output already exists')
    report=json.loads((args.calibration/'report.json').read_text())
    if not report['completed'] or report['errors']:raise ValueError('Incomplete calibration')
    cases=[c for c in report['cases'] if c['on_road'] and c['direction']]
    train=[c for c in cases if c['speed']!=850 and c['frames']!=8]
    fits=[]
    for delay in range(5):
        def residual(parameters):return np.concatenate([simulate(c['frames'],c['direction'],*parameters,delay)-c['yaw'] for c in train])
        fit=least_squares(residual,[.0015,.0015],bounds=([.0002,.0002],[.004,.004]))
        fits.append((np.mean(fit.fun**2),delay,fit.x))
    _,delay,(accel,drag)=min(fits,key=lambda x:x[0])
    errors=[]
    for c in cases:
        pred=simulate(c['frames'],c['direction'],accel,drag,delay)
        errors.append(dict(speed=c['speed'],frames=c['frames'],direction=c['direction'],
                           held_out=c['speed']==850 or c['frames']==8,
                           rms_yaw_deg=float(np.sqrt(np.mean(np.degrees(pred-np.array(c['yaw']))**2)))))
    model=dict(version='steering_response_v1',accel_rad_per_frame2=float(accel),coast_drag_rad_per_frame2=float(drag),
               delay_frames=delay,max_target_rate_rad_per_frame=float(np.radians(.9)),
               calibration_report_sha256=sha256(args.calibration/'report.json'),
               calibration_config_sha256=sha256(args.calibration/'config.json'),
               scope='Same Mario straight-road state, targets 250/450/650/850, controlled speed feedback during calibration only. '
                     'Camera yaw model, not guaranteed vehicle-body dynamics. 8-frame pulses and speed 850 excluded from fitting.',
               errors=errors)
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(model,indent=2),encoding='utf-8')
    print(json.dumps(model,indent=2))


if __name__=='__main__':main()
