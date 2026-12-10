"""Restore the neutral countdown checkpoint and record human driving only."""
from datetime import datetime
import argparse
import json
from pathlib import Path
import shutil
import socket
import sys
import threading
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from Project2.prediction.control.launch_road import ROOT, PINNED
from Project2.prediction.src import lap_recorder, mgba_launch, recording_archive as archive
from Project2.prediction.src.branch_probe import lua_literal
from Project2.SupervisedLearning.src import common


def read_checkpoint(profile, emulator=None):
    data=json.loads(Path(profile).read_text(encoding='utf-8'))
    if data.get('format')!='manual_countdown_v1': raise ValueError('Unsupported countdown checkpoint profile')
    state=(ROOT/data['state_path']).resolve()
    if archive.sha256(state)!=data['state_sha256']: raise ValueError('Countdown state hash changed')
    runtime=archive.runtime_provenance(emulator=emulator or PINNED)
    if runtime['rom']['sha256']!=data['rom_sha256']: raise ValueError('Checkpoint ROM differs from loaded ROM')
    if runtime['emulator']['sha256']!=data['emulator_sha256']:
        raise ValueError('Use the mGBA executable matching the countdown checkpoint')
    return data,state,runtime


def bootstrap_text(state, recorder, directory, frame, crc32):
    # No menu, automatic driver, or STEP connection is created in this session.
    return '''local init
init=callbacks:add('frame',function()
    callbacks:remove(init)
    local ok,err=pcall(function()
        if MKSC_menu then MKSC_menu.stop() end
        if MKSC_reader then MKSC_reader.stop() end
        if MKSC_probe then MKSC_probe.stop() end
        if MKSC_lap then MKSC_lap.stop() end
        if MKSC_replay then MKSC_replay.stop() end
        emu:setKeys(0)
        assert(emu:loadStateFile(@STATE@,31),'countdown_load_failed')
        emu:setKeys(0)
        local crc=emu:checksum(0):gsub('.',function(c) return string.format('%02x',string.byte(c)) end)
        assert(crc==@CRC@,'checkpoint_ROM_mismatch')
        assert(emu:currentFrame()==@FRAME@,'checkpoint_frame_mismatch')
        assert(emu:read8(0x03003621)==4,'checkpoint_not_Peach')
        assert(emu:read32(0x03002E20)==0x0805167D,'checkpoint_not_race_scene')
        assert(emu:read8(0x03003C5F)==127,'checkpoint_not_prestart')
        assert(emu:read16(0x03003C56)==0 and emu:getKeys()==0,'checkpoint_not_neutral')
        emu:screenshot(@DIRECTORY@..'/restored.png')
        dofile(@RECORDER@)
        local f=assert(io.open(@DIRECTORY@..'/restore.json','w'))
        f:write(string.format('{"verified":true,"frame":%d,"course_id":4,"lap_counter":127,"speed":0,"keys":0,"driving":"human"}',emu:currentFrame()))
        f:close()
        console:log('MANUAL CONTROL READY: use your keyboard/controller. Recording starts at the first crossing.')
    end)
    if not ok then
        local f=assert(io.open(@DIRECTORY@..'/restore_error.txt','w'));f:write(tostring(err));f:close()
        console:error(tostring(err))
    end
end)
'''.replace('@STATE@',lua_literal(Path(state).as_posix())).replace('@CRC@',lua_literal(crc32)).replace('@FRAME@',str(frame)).replace('@DIRECTORY@',lua_literal(Path(directory).as_posix())).replace('@RECORDER@',lua_literal(Path(recorder).as_posix()))


def run(args):
    data,state,runtime=read_checkpoint(args.checkpoint,args.emulator)
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    output=(args.output or ROOT/'Project2/prediction/prediction_data'/f'manual_lap_{stamp}').resolve()
    race_id=args.race_id or f'manual_{stamp}'
    listener=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    process=None; log=None; stop=threading.Event(); monitor=None; handed_off=threading.Event()
    try:
        listener.bind(('127.0.0.1',0));listener.listen(1)
        manifest=lap_recorder.prepare_recording(output,race_id,interval=args.interval,
            port=listener.getsockname()[1],runtime=runtime,laps=args.laps)
        source=dict(kind='manual',human_demonstration=True,auto_load=True,
            origin='restored neutral countdown; no automatic driving inputs',
            countdown_checkpoint=data,initial_state_sha256=data['state_sha256'],
            split_group='countdown_'+data['state_sha256'])
        manifest['control_source']=source
        common.write_json(output/'recording.json',manifest)
        control=output/'control';control.mkdir()
        restored_state=output/'provenance/countdown.state'
        shutil.copyfile(state,restored_state)
        shutil.copyfile(args.checkpoint,output/'provenance/countdown_profile.json')
        shutil.copyfile(__file__,output/'provenance/launch_manual.py')
        bootstrap=output/'bootstrap.lua'
        bootstrap.write_text(bootstrap_text(restored_state,output/'record_lap.lua',control,data['frame'],runtime['rom']['crc32']),encoding='utf-8')
        shutil.copyfile(bootstrap,output/'provenance/bootstrap.lua')
        if args.prepare_only:
            print(f'Prepared only: {output}. No listener remains; rerun with a fresh output to record.',flush=True)
            return 0
        log=(control/'emulator.log').open('w',encoding='utf-8')
        process=mgba_launch.launch_script(runtime['emulator']['path'],runtime['rom']['path'],bootstrap,log)
        common.write_json(output/'provenance/launch.json',dict(pid=process.pid,mode='manual_countdown',emulator=runtime['emulator']))
        print(f'Loading countdown checkpoint. Output: {output}',flush=True)
        print('Manual driving only. Default keyboard: X = A/accelerate, arrows = steering. Focus the mGBA game window.',flush=True)
        def watch():
            while not stop.wait(.1):
                if (control/'restore_error.txt').exists():
                    print('Restore failed: '+(control/'restore_error.txt').read_text(encoding='utf-8'),flush=True)
                    stop.set();break
                if (control/'restore.json').exists() and not handed_off.is_set():
                    handed_off.set()
                    print('READY FOR MANUAL DRIVING. All automatic input callbacks are absent. Cross the start line to begin recording.',flush=True)
                if process.poll() is not None:
                    stop.set();break
        monitor=threading.Thread(target=watch,daemon=True);monitor.start()
        report=lap_recorder.record(manifest,output,args.connect_timeout,args.idle_timeout,listener=listener,stop_event=stop)
        stop.set();monitor.join(timeout=2)
        if (control/'restore.json').exists():
            shutil.copyfile(control/'restore.json',output/'provenance/restore.json')
        if (control/'restore_error.txt').exists():
            shutil.copyfile(control/'restore_error.txt',output/'provenance/restore_error.txt')
        log.flush();shutil.copyfile(control/'emulator.log',output/'provenance/emulator.log')
        archive.seal_archive(output)
        print(json.dumps(report,indent=2),flush=True)
        complete=report.get('complete_race') if args.laps==3 else report.get('complete_lap')
        if complete and args.laps==1:
            try:
                selected=lap_recorder.sample_recording(output,count=args.num_anchors,seed=args.seed,min_gap=args.min_gap_frames)
                print(f'Selected anchors: {selected}',flush=True)
            except ValueError as error:
                print(f'Recording saved; anchor selection needs adjustment: {error}',flush=True)
        return 0 if complete else 1
    finally:
        stop.set();listener.close()
        if monitor: monitor.join(timeout=2)
        if log: log.close()
        # Before handoff, a failed launch belongs to us. After handoff the
        # human is driving: ending recording must not close their game.
        if not handed_off.is_set(): mgba_launch.stop_owned_process(process)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--checkpoint',type=Path,default=ROOT/'Project2/prediction/examples/manual_start.json')
    p.add_argument('--output',type=Path);p.add_argument('--race-id');p.add_argument('--emulator',type=Path)
    p.add_argument('--laps',type=int,choices=(1,3),default=1)
    p.add_argument('--interval',type=int,default=30)
    p.add_argument('--connect-timeout',type=float,default=45);p.add_argument('--idle-timeout',type=float,default=600)
    p.add_argument('--prepare-only',action='store_true')
    lap_recorder.selection_arguments(p)
    args=p.parse_args(argv)
    if (not 0<args.connect_timeout<=600 or not 0<args.idle_timeout<=3600
            or args.num_anchors<1 or args.min_gap_frames<1):
        p.error('Invalid recording timeout/sample count/gap')
    try: return run(args)
    except (OSError,ValueError,RuntimeError) as error: p.error(str(error))


if __name__=='__main__': raise SystemExit(main())
