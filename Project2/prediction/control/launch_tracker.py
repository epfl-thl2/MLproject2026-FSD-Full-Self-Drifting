"""Run the experimental kart-relative road tracker in the fixed Time Trial scene."""
from pathlib import Path
from datetime import datetime
import argparse,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from Project2.prediction.control.launch_road import ROOT,PINNED
from Project2.prediction.control import autodrive_road


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path);p.add_argument('--laps',type=int,choices=(1,3),default=1)
    p.add_argument('--tracker-config',type=Path,default=ROOT/'Project2/prediction/examples/road_tracker_smooth.json')
    a=p.parse_args(argv);stamp=datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    output=a.output or ROOT/'Project2/prediction/prediction_data'/f'tracker_live_{stamp}'
    return autodrive_road.main(['--launch','--emulator',str(PINNED),'--checkpoint',str(ROOT/'Project2/prediction/examples/time_trial_start.json'),
        '--config',str(ROOT/'Project2/prediction/examples/road_time_trial_controller.json'),
        '--widths',str(ROOT/'Project2/prediction/examples/road_follow_widths.json'),
        '--road-tracker','--tracker-config',str(a.tracker_config),'--output',str(output),'--race-id',f'tracker_{stamp}',
        '--laps',str(a.laps),'--dashboard','--connect-timeout','45','--max-seconds','600'])


if __name__=='__main__':raise SystemExit(main())
