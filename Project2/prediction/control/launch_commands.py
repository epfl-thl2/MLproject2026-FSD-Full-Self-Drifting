"""One-click Time Trial with visible upcoming Command hints (rule driver by default)."""
from pathlib import Path
from datetime import datetime
import argparse
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from Project2.prediction.control.launch_road import ROOT,PINNED
from Project2.prediction.control import autodrive_road


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--profile',type=Path,default=ROOT/'Project2/prediction/examples/command_demo.json')
    p.add_argument('--output',type=Path);p.add_argument('--execute',action='store_true',help='Experimental: let the learned model control the car')
    p.add_argument('--laps',type=int,choices=(1,3),default=1,help='Default: validated single-lap rule-driver demonstration')
    a=p.parse_args(argv);profile=json.loads(a.profile.read_text(encoding='utf-8'))
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    output=a.output or ROOT/'Project2/prediction/prediction_data'/f'command_live_{stamp}'
    args=['--launch','--emulator',str(PINNED),'--checkpoint',str(ROOT/profile['checkpoint']),
          '--config',str(ROOT/profile['controller']),'--command-model',str(ROOT/profile['model']),
          '--widths',str(ROOT/'Project2/prediction/examples/road_follow_widths.json'),
          '--output',str(output),'--race-id',f'command_{stamp}','--laps',str(a.laps),
          '--dashboard','--connect-timeout','45','--max-seconds','240']
    if a.execute: args.append('--command-execute')
    return autodrive_road.main(args)


if __name__=='__main__': raise SystemExit(main())
