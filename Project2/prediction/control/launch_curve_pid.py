"""Start the independent curve-PID experiment from the verified countdown."""
from datetime import datetime
from pathlib import Path
import argparse
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from Project2.prediction.control.launch_road import ROOT,PINNED
from Project2.prediction.control import autodrive_road


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path)
    p.add_argument('--laps',type=int,choices=(1,3),default=1)
    p.add_argument('--max-seconds',type=float,default=300)
    p.add_argument('--config',type=Path,default=ROOT/'Project2/prediction/examples/curve_pid_min_speed.json')
    p.add_argument('--no-dashboard',action='store_true')
    a=p.parse_args(argv)
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    output=a.output or ROOT/'Project2/prediction/prediction_data'/f'curve_pid_{stamp}'
    args=['--launch','--emulator',str(PINNED),'--close-on-finish',
          '--checkpoint',str(ROOT/'Project2/prediction/examples/time_trial_start.json'),
          '--config',str(ROOT/'Project2/prediction/examples/road_time_trial_controller.json'),
          '--widths',str(ROOT/'Project2/prediction/examples/road_follow_widths.json'),
          '--road-tracker','--tracker-config',str(ROOT/'Project2/prediction/examples/road_tracker_smooth.json'),
          '--curve-pid','--output',str(output),'--race-id',f'curve_pid_{stamp}',
          '--laps',str(a.laps),'--connect-timeout','45','--max-seconds',str(a.max_seconds)]
    if a.config:args+=['--curve-pid-config',str(a.config)]
    if not a.no_dashboard:args+=['--dashboard']
    return autodrive_road.main(args)


if __name__=='__main__':raise SystemExit(main())
