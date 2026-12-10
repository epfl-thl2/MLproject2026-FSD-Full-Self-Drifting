"""Create a neutral countdown checkpoint using menu inputs only, never driving."""
from datetime import datetime
import argparse
import json
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from Project2.prediction.control.launch_road import ROOT, PINNED, PINNED_SHA256
from Project2.prediction.src import mgba_launch, recording_archive as archive
from Project2.prediction.src.branch_probe import lua_literal


def prepare(output, emulator, offsets, mode='gp'):
    runtime=archive.runtime_provenance(emulator=emulator)
    output.mkdir(parents=True,exist_ok=False)
    (output/'runtime.json').write_text(json.dumps(runtime,indent=2),encoding='utf-8')
    menu=(Path(__file__).parent.parent/'src/peach_menu.lua').read_text(encoding='utf-8')
    menu=menu.replace('@OUTPUT@',lua_literal(output.as_posix())).replace('belongs to v8','belongs to the human driver')
    sequence=('8,1,16,1,1,64,32,1,1,1,1,1' if mode=='time_trial' else '8,1,1,1,64,32,1,1,1,1,1,1')
    menu=menu.replace('local sequence={8,1,1,1,64,32,1,1,1,1}',
                      'local sequence={'+sequence+'}')
    (output/'mode.json').write_text(json.dumps(dict(mode=mode)),encoding='utf-8')
    (output/'menu.lua').write_text(menu,encoding='utf-8')
    template=(Path(__file__).parent.parent/'src/manual_start.lua').read_text(encoding='utf-8')
    template=template.replace('@OUTPUT@',lua_literal(output.as_posix())).replace('@OFFSETS@',lua_literal(offsets))
    (output/'bootstrap.lua').write_text(template,encoding='utf-8')
    process=None
    try:
        with (output/'emulator.log').open('w',encoding='utf-8') as log:
            process=mgba_launch.launch_script(emulator,runtime['rom']['path'],output/'bootstrap.lua',log)
            deadline=time.monotonic()+100
            while not (output/'done.json').exists():
                if process.poll() is not None: raise RuntimeError('Emulator exited before checkpoint capture')
                if (output/'error.txt').exists(): raise RuntimeError((output/'error.txt').read_text())
                if time.monotonic()>deadline: raise TimeoutError('Countdown checkpoint capture timed out')
                time.sleep(.2)
            print(f'Countdown states saved: {output}',flush=True)
    finally:
        mgba_launch.stop_owned_process(process)
    return runtime


def write_profile(output, offset, runtime, profile, mode='gp'):
    stem=output/f'countdown_{offset}'
    data=json.loads(stem.with_suffix('.json').read_text(encoding='utf-8'))
    data.update(format='manual_countdown_v1',
        state_path=stem.with_suffix('.state').relative_to(ROOT).as_posix(),
        state_sha256=archive.sha256(stem.with_suffix('.state')),
        preview_path=stem.with_suffix('.png').relative_to(ROOT).as_posix(),
        rom_sha256=runtime['rom']['sha256'], emulator_sha256=runtime['emulator']['sha256'],
        mode=mode,
        menu_preset=('Single Player / Time Trial / Mario / Peach Circuit' if mode=='time_trial' else
                     'Single Player / Mario GP / 50cc / Mario / Mushroom Cup / Peach Circuit'))
    profile.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
    return data


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path)
    p.add_argument('--emulator',type=Path,default=PINNED)
    p.add_argument('--offsets',type=int,nargs='+')
    p.add_argument('--mode',choices=('gp','time_trial'),default='gp')
    p.add_argument('--install',action='store_true',help='Use the single captured checkpoint for run_record.cmd')
    a=p.parse_args(argv)
    if a.offsets is None: a.offsets=[240 if a.mode=='time_trial' else 480]
    if any(not 60<=n<=600 for n in a.offsets) or len(set(a.offsets))!=len(a.offsets):
        p.error('Offsets must be unique video-frame delays in 60..600')
    if a.install and len(a.offsets)!=1: p.error('--install requires exactly one offset')
    if a.emulator==PINNED and archive.sha256(PINNED)!=PINNED_SHA256: p.error('Pinned emulator hash changed')
    out=(a.output or ROOT/'Project2/prediction/prediction_data'/datetime.now().strftime('manual_start_%Y%m%d_%H%M%S')).resolve()
    runtime=prepare(out,a.emulator.resolve(),sorted(a.offsets),a.mode)
    if len(a.offsets)==1:
        write_profile(out,a.offsets[0],runtime,out/'checkpoint.json',a.mode)
        if a.install:
            target='time_trial_start.json' if a.mode=='time_trial' else 'manual_start.json'
            write_profile(out,a.offsets[0],runtime,ROOT/'Project2/prediction/examples'/target,a.mode)
    return 0


if __name__=='__main__': raise SystemExit(main())
