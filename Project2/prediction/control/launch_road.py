"""One command: start mGBA, load Lua, select Peach Circuit, drive and record."""
from datetime import datetime
import argparse
import hashlib
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from Project2.prediction.control import autodrive_road

ROOT=Path(__file__).resolve().parents[3]
PINNED=ROOT/'tmp/mgba-cli-apr01/mGBA-build-2026-04-01-win64-9034-701a4f79623548f594567117ef82aa4944f2a62b/mGBA.exe'
PINNED_SHA256='c5b1fdb81e5db3faa0b2da6262380caa4f779e1c14b2fd3e3896046ea4bee087'


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--emulator',type=Path)
    p.add_argument('--config',type=Path)
    p.add_argument('--output',type=Path)
    p.add_argument('--max-seconds',type=float,default=600)
    p.add_argument('--no-dashboard',action='store_true',help='Do not open the live information window')
    p.add_argument('--laps',type=int,choices=(1,3),default=3,help='Default: complete three-lap race; use 1 for the previous single-lap run')
    p.add_argument('--widths',type=Path,default=ROOT/'Project2/prediction/examples/road_follow_widths.json')
    a=p.parse_args(argv)
    exe=a.emulator or PINNED
    if not exe.is_file():
        p.error('Compatible mGBA missing. See docs/control/road_autopilot.md or provide --emulator PATH.')
    if not a.emulator and hashlib.sha256(exe.read_bytes()).hexdigest()!=PINNED_SHA256:
        p.error('Pinned mGBA hash changed; verify the executable before using --emulator explicitly.')
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    output=a.output or ROOT/'Project2/prediction/prediction_data'/f'road_follow_live_{stamp}'
    args=['--launch','--emulator',str(exe),'--auto-menu','--output',str(output),
          '--race-id',f'rgb_{stamp}','--connect-timeout','45','--max-seconds',str(a.max_seconds),'--laps',str(a.laps)]
    config=a.config or (ROOT/'Project2/prediction/examples/road_race_controller.json' if a.laps==3 else None)
    if config: args+=['--config',str(config)]
    if not a.no_dashboard: args+=['--dashboard']
    if not a.widths.is_file(): p.error(f'Road width prior missing: {a.widths}')
    args+=['--widths',str(a.widths)]
    return autodrive_road.main(args)


if __name__=='__main__': raise SystemExit(main())
