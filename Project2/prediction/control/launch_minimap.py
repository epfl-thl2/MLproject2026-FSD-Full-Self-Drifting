"""Run the image-only minimap-guided experiment from the saved Time Trial start."""
from datetime import datetime
from pathlib import Path
import argparse,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from Project2.prediction.control.launch_road import ROOT,PINNED
from Project2.prediction.control import autodrive_road


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path);p.add_argument('--laps',type=int,choices=(1,3),default=1)
    p.add_argument('--max-seconds',type=float,default=600)
    p.add_argument('--config',type=Path,default=ROOT/'Project2/prediction/examples/minimap_short_preview.json')
    p.add_argument('--no-dashboard',action='store_true')
    p.add_argument('--local-primary',action='store_true',help='Experimental local-road steering with minimap preview')
    p.add_argument('--speed-control',action='store_true',help='Experimental calibrated speed/yaw-rate control')
    p.add_argument('--speed-config',type=Path)
    a=p.parse_args(argv);stamp=datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    output=a.output or ROOT/'Project2/prediction/prediction_data'/f'minimap_live_{stamp}'
    args=['--launch','--emulator',str(PINNED),'--close-on-finish',
          '--checkpoint',str(ROOT/'Project2/prediction/examples/time_trial_start.json'),
          '--config',str(ROOT/'Project2/prediction/examples/road_time_trial_controller.json'),
          '--widths',str(ROOT/'Project2/prediction/examples/road_follow_widths.json'),
          '--road-tracker','--tracker-config',str(ROOT/'Project2/prediction/examples/road_tracker_smooth.json'),
          '--minimap-asset',str(ROOT/'Project2/prediction/examples/peach_minimap.json'),
          '--output',str(output),'--race-id',f'minimap_{stamp}','--laps',str(a.laps),
          '--connect-timeout','45','--max-seconds',str(a.max_seconds)]
    if a.config:args+=['--minimap-config',str(a.config)]
    if a.local_primary or a.speed_control:args+=['--minimap-local']
    if a.speed_control:args+=['--steering-response',str(ROOT/'Project2/prediction/examples/steering_response.json')]
    if a.speed_config:args+=['--speed-config',str(a.speed_config)]
    if not a.no_dashboard:args+=['--dashboard']
    return autodrive_road.main(args)


if __name__=='__main__':raise SystemExit(main())
