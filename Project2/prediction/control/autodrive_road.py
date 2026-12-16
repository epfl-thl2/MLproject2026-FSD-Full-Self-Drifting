"""Record one lap or a full Peach Circuit race with RGB rules, no learned policy.

Use --launch --emulator PATH to load the bootstrap automatically in a compatible
mGBA Qt build. Otherwise load the printed bootstrap manually. --auto-menu needs
no game keys. Ctrl+C releases keys and retains incomplete evidence.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
import argparse
from dataclasses import asdict,replace
import json
import shutil
import socket
import threading
import time
from Project2.SupervisedLearning.src import common
from Project2.prediction.src import lap_recorder, race_telemetry, recording_archive as archive
from Project2.prediction.src import road_edges, road_follow, road_bridge, mgba_launch, road_dashboard
from Project2.prediction.src.branch_probe import lua_literal, decode_snapshot
from Project2.prediction.evaluation.replay_road_follow import summary as decision_summary


def release_and_close(reader):
    try:
        reader.release()
    finally:
        reader.close()


def archive_grass_fraction(output):
    count=grass=0
    path=output/'raw_stream.jsonl'
    if path.exists():
        for line in path.read_text(encoding='utf-8').splitlines():
            r=json.loads(line)
            if r['type']=='frame':
                count+=1
                grass+=decode_snapshot(r)['telemetry']['terrainType']==4
    return dict(recorded_frames=count,grass_frames=grass,grass_frame_fraction=grass/count if count else None)


def recorded_lap_decisions(logs, report):
    start,end=report.get('start_frame'),report.get('end_frame')
    if start is None or end is None:
        return []
    return [r for r in logs if start<=r['frame']<end]


def run(args):
    cfg=road_follow.RoadFollowConfig(**(json.loads(args.config.read_text()) if args.config else {}))
    if args.road_tracker:cfg=replace(cfg,max_hold_decisions=0)
    widths=json.loads(args.widths.read_text()) if args.widths else {}
    follower=road_follow.RoadFollower(cfg,widths.get('half_widths'))
    curve_controller=None
    minimap_controller=None
    tracker=None
    if args.road_tracker:
        from Project2.prediction.src import road_tracker
        tracking_cfg=road_tracker.TrackerConfig(**(json.loads(args.tracker_config.read_text()) if args.tracker_config else {}))
        tracker=road_tracker.RoadTracker(tracking_cfg,widths.get('half_widths'),cfg.lookahead_row)
    if getattr(args,'curve_pid',False):
        from Project2.prediction.src import curve_pid
        if not tracker or not tracking_cfg.curve_smoothing:raise ValueError('Curve PID requires smoothed road tracking')
        curve_cfg=curve_pid.CurvePIDConfig(**(json.loads(args.curve_pid_config.read_text()) if args.curve_pid_config else {}))
        curve_controller=curve_pid.CurvePIDFollower(curve_cfg,cfg)
    if getattr(args,'minimap_asset',None):
        from Project2.prediction.src import minimap,minimap_control
        if not tracker:raise ValueError('Minimap control requires the visual motion tracker')
        minimap_cfg=minimap_control.MinimapControlConfig(**(json.loads(args.minimap_config.read_text()) if args.minimap_config else {}))
        minimap_controller=minimap_control.MinimapFollower(args.minimap_asset,minimap_cfg,cfg,widths.get('half_widths'))
        if getattr(args,'minimap_local',False):
            from Project2.prediction.src import minimap_local
            minimap_controller=minimap_local.LocalMinimapFollower(args.minimap_asset,minimap_cfg,cfg,widths.get('half_widths'))
            if getattr(args,'steering_response',None):
                from Project2.prediction.src import speed_control
                speed_cfg=speed_control.SpeedControlConfig(**(json.loads(args.speed_config.read_text()) if args.speed_config else {}))
                minimap_controller=speed_control.SpeedAwareFollower(args.minimap_asset,minimap_cfg,cfg,widths.get('half_widths'),response=args.steering_response,policy=speed_cfg)
    forecaster=None;command_actuator=road_follow.RoadFollower(cfg)
    if args.command_model:
        from Project2.prediction.src import command_forecast
        forecaster=command_forecast.Forecaster(args.command_model)
    output=args.output.resolve(); runtime=output/'control'
    reader=road_bridge.RoadReader(host='127.0.0.1',port=0,screenshot_path=runtime/'current.png')
    listener=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    emulator_process=None; emulator_log=None; dashboard=None; keep_finished_game=False; finish_seen=False
    source=dict(kind='rgb_road',auto_menu=args.auto_menu,human_demonstration=False,split=args.split,
                origin='fresh boot and menu; no savestate restore',decision_frames=4,
                controller=asdict(cfg),half_widths=widths,telemetry_schema=race_telemetry.SCHEMA,
                target_laps=args.laps,
                menu_preset=(dict(mode='Mario GP',engine='50cc',character='Mario',cup='Mushroom',course='Peach Circuit',
                                 validation='Course and active scene checked; character is a fixed menu preset') if args.auto_menu else None),
                lockstep='opt-in generated bridge; READ and SHOT stay at completed boundary; STEP advances 4 frames')
    if forecaster:
        source.update(command_model_sha256=archive.sha256(args.command_model),command_execute=args.command_execute,
                      command_inputs='RGB-derived road features at current frame and 8/16 frames earlier; no RAM or future images')
    if tracker:
        source.update(road_tracker=asdict(tracking_cfg),road_tracker_inputs='RGB history only; kart-relative ground boundary tracking',
                      control_schema='tracked_road_v1')
    if curve_controller:
        source.update(curve_pid=asdict(curve_cfg),control_schema='curve_pid_v2',
                      curve_pid_inputs='Smoothed RGB road map and image-estimated motion only; no telemetry speed or terrain',
                      tracker_curve_control='Dedicated curve PID consumes map_rows; legacy tracker target controls are bypassed')
    if minimap_controller:
        source.update(minimap_controller=asdict(minimap_cfg),control_schema='minimap_rgb_v1',
                      minimap_asset_sha256=archive.sha256(args.minimap_asset),
                      minimap_inputs='Current/past RGB marker and image-only ego-motion; static known-course RGB calibration; no runtime pose/speed RAM')
        if getattr(args,'minimap_local',False):
            source.update(control_schema='minimap_local_v1',local_controller=asdict(minimap_controller.road.config),fusion_policy='Supported local curve or fresh RGB steers; minimap previews speed and takes over for at most 240 frames')
            if getattr(args,'steering_response',None):
                source.update(control_schema='speed_yaw_rate_v1',speed_policy=asdict(speed_cfg),steering_response_sha256=archive.sha256(args.steering_response),
                              steering_inputs='RGB-derived road and motion only; offline calibrated camera response model')
    checkpoint=None
    if args.checkpoint:
        from Project2.prediction.collection.launch_manual import read_checkpoint
        checkpoint,state_path,_=read_checkpoint(args.checkpoint,args.emulator)
        source.update(origin='restored countdown checkpoint',countdown_checkpoint=checkpoint,
                      initial_state_sha256=checkpoint['state_sha256'],split_group='countdown_'+checkpoint['state_sha256'],
                      menu_preset=checkpoint['menu_preset'])
    try:
        reader.start(); listener.bind(('127.0.0.1',0)); listener.listen(1)
        runtime_info=archive.runtime_provenance(emulator=args.emulator)
        manifest=lap_recorder.prepare_recording(output,args.race_id,port=listener.getsockname()[1],
                                               runtime=runtime_info,control_source=source,laps=args.laps)
        runtime.mkdir()
        driver=road_bridge.write_bridge(runtime/'driver.lua','127.0.0.1',reader.port,runtime/'current.png',start_locked=bool(checkpoint))
        bootstrap=output/'bootstrap.lua'
        lines=['if MKSC_menu then MKSC_menu.stop() end','if MKSC_lap then MKSC_lap.stop() end',
               'if MKSC_probe then MKSC_probe.stop() end','if MKSC_reader then MKSC_reader.stop() end',
               'if MKSC_replay then MKSC_replay.stop() end','emu:reset()','local init',
               'init = callbacks:add("frame",function()','callbacks:remove(init)',
               f'dofile({lua_literal(driver.as_posix())})',
               f'dofile({lua_literal((output/"record_lap.lua").as_posix())})']
        if checkpoint:
            copied=output/'provenance/countdown.state';shutil.copyfile(state_path,copied)
            shutil.copyfile(args.checkpoint,output/'provenance/countdown_profile.json')
            restore=[f'assert(emu:loadStateFile({lua_literal(copied.as_posix())},31),"countdown_load_failed")',
                     'emu:setKeys(0)',f'assert(emu:currentFrame()=={int(checkpoint["frame"])},"checkpoint_frame_mismatch")',
                     'assert(emu:read8(0x03003621)==4 and emu:read32(0x03002E20)==0x0805167D,"checkpoint_scene_mismatch")',
                     'assert(emu:read8(0x03003C5F)==127 and emu:read16(0x03003C56)==0,"checkpoint_not_neutral_prestart")',
                     f'emu:screenshot({lua_literal((runtime/"restored.png").as_posix())})']
            lines[9:9]=restore
        if args.auto_menu:
            menu=Path(__file__).parent.parent/'src/peach_menu.lua'
            menu_source=menu.read_text(encoding='utf-8').replace('@OUTPUT@',lua_literal(runtime.as_posix())).replace('belongs to v8','belongs to the RGB road controller')
            # A fresh portable build can need another confirmation at cup OK.
            # The scene/lap guard stops these bounded pulses before driving.
            menu_source=menu_source.replace('local sequence={8,1,1,1,64,32,1,1,1,1}',
                                            'local sequence={8,1,1,1,64,32,1,1,1,1,1,1}')
            (runtime/'peach_menu.lua').write_text(menu_source,encoding='utf-8')
            lines.append(f'dofile({lua_literal((runtime/"peach_menu.lua").as_posix())})')
            shutil.copy2(menu,output/'provenance'/menu.name)
        bootstrap.write_text('\n'.join(lines+['end)'])+'\n',encoding='utf-8')
        for path in [Path(__file__),Path(road_follow.__file__),Path(road_edges.__file__),Path(road_bridge.__file__),Path(mgba_launch.__file__),Path(road_dashboard.__file__),bootstrap,driver]:
            shutil.copy2(path,output/'provenance'/path.name)
        common.write_json(output/'provenance/controller_config.json',source)
        if forecaster:
            shutil.copyfile(args.command_model,output/'provenance/command_model.pt')
            shutil.copyfile(command_forecast.__file__,output/'provenance/command_forecast.py')
        if tracker:
            from Project2.prediction.src import bev,visual_odometry,road_curve
            for module in (road_tracker,bev,visual_odometry,road_curve):shutil.copyfile(module.__file__,output/'provenance'/Path(module.__file__).name)
        if curve_controller:shutil.copyfile(curve_pid.__file__,output/'provenance/curve_pid.py')
        if minimap_controller:
            from Project2.prediction.src import curve_pid
            for module in (minimap,minimap_control,curve_pid):shutil.copyfile(module.__file__,output/'provenance'/Path(module.__file__).name)
            shutil.copyfile(args.minimap_asset,output/'provenance/minimap_asset.json')
            if getattr(args,'minimap_local',False):shutil.copyfile(minimap_local.__file__,output/'provenance/minimap_local.py')
            if getattr(args,'steering_response',None):
                shutil.copyfile(speed_control.__file__,output/'provenance/speed_control.py')
                shutil.copyfile(args.steering_response,output/'provenance/steering_response.json')
        if args.prepare_only:
            common.write_json(output/'provenance/autodrive_summary.json',dict(status='prepared_only',complete_lap=False,source=source))
            print(f'Prepared only: {output}. No listener remains. DO NOT load this bootstrap; run again with a fresh output and without --prepare-only.',flush=True)
            return 0
        result={}; stop=threading.Event()
        def receive():
            try:
                result['report']=lap_recorder.record(manifest,output,args.connect_timeout,120,listener=listener,stop_event=stop)
            except Exception as error:
                result['error']=repr(error)
        thread=threading.Thread(target=receive,daemon=True); thread.start()
        failure=None; logs=[]; released=False
        try:
            if args.dashboard:
                try:
                    dashboard=road_dashboard.DashboardPublisher(runtime)
                    dashboard.publish('waiting',summary=dict(target_laps=args.laps),force=True)
                except OSError as error:
                    print(f'Dashboard unavailable: {error}. Driving continues.',flush=True)
            if args.launch:
                emulator_log=(runtime/'emulator.log').open('w',encoding='utf-8')
                emulator_process=mgba_launch.launch_script(runtime_info['emulator']['path'],
                    runtime_info['rom']['path'],bootstrap,emulator_log)
                common.write_json(output/'provenance/launch.json',dict(pid=emulator_process.pid,
                    emulator=runtime_info['emulator'],script=str(bootstrap),automatic_script_loading=True))
                print(f'Automatically launched mGBA with bootstrap; pid={emulator_process.pid}. No manual script loading needed.',flush=True)
            else:
                print('\nMANUAL STEP: mGBA Tools > Scripting (工具 > 脚本), run:',flush=True)
                print(f'dofile({lua_literal(bootstrap.as_posix())})',flush=True)
                print('Resume emulation. Auto-menu selects Peach Circuit; do not press game keys.',flush=True)
            reader.wait_for_mgba(timeout=args.connect_timeout)
            original_timeout=reader.timeout
            reader.timeout=args.connect_timeout
            deadline=time.monotonic()+args.max_seconds
            started=False; last_wait=0.
            with (output/'provenance/road_decisions.jsonl').open('w',encoding='utf-8',buffering=1) as handle:
                while thread.is_alive() and time.monotonic()<deadline:
                    state=reader.read()
                    reader.timeout=original_timeout
                    if not started:
                        if not race_telemetry.is_peach(state) or not race_telemetry.is_active_race(state):
                            if dashboard: dashboard.publish('menu',state=state)
                            if time.monotonic()-last_wait>10:
                                print(f"Waiting for Peach race: frame={state['frame']} lap={state.get('lap')} course={state.get('course_id')}",flush=True)
                                last_wait=time.monotonic()
                            time.sleep(.05); continue
                        reader.lock(); state=reader.read(); started=True
                        if checkpoint:
                            state=reader.prime_checkpoint(checkpoint['frame'])
                            common.write_json(output/'provenance/restore_boundary.json',dict(saved_frame=checkpoint['frame'],
                                first_decision_frame=state['frame'],normalization='one neutral frame after saved state'))
                        print('RGB controller active in four-frame lockstep.',flush=True)
                    if args.laps==3 and race_telemetry.is_peach(state) and state.get('lap')==3:
                        finish_seen=True
                        # Release the frame lock so the recorder can flush its
                        # endpoint and the game can show the finish animation.
                        reader.release(); released=True
                        if dashboard: dashboard.publish('finishing',state=state,force=True)
                        thread.join(timeout=15)
                        break
                    if not race_telemetry.is_peach(state) or not race_telemetry.is_active_race(state):
                        raise RuntimeError('Left active Peach Circuit')
                    # Give recorder thread a chance to finish before another action.
                    if result.get('report',{}).get('complete_race' if args.laps==3 else 'complete_lap'):
                        break
                    rgb=reader.capture_rgb()
                    same=reader.read()
                    if same['frame']!=state['frame'] or same['generation']!=state['generation']:
                        raise RuntimeError('Frame advanced during Python observation; lockstep failed')
                    if tracker:
                        raw_perception=road_edges.control_observation(rgb,widths.get('half_widths'),lookahead_row=cfg.lookahead_row)
                        perception=tracker.update(rgb,state['frame'],observation=raw_perception)
                        decision=(minimap_controller.control(rgb,perception,raw_perception,state['frame']) if minimap_controller else
                                  curve_controller.control(perception,state['frame']) if curve_controller else
                                  follower.control(perception,{'terrainType':4 if perception.get('visual_offroad') else 0}))
                        decision['raw_perception']=raw_perception
                        decision['raw_fresh']=bool(raw_perception['fresh'])
                        if not curve_controller and not minimap_controller:decision['fresh']=bool(raw_perception['fresh'])
                        if not curve_controller and not minimap_controller and perception['fresh'] and not raw_perception['fresh']:
                            decision['mode']='tracked_prediction'
                    else:
                        decision=follower.update(rgb,state)
                    if forecaster:
                        inference_start=time.perf_counter()
                        command=forecaster.update(decision['perception'],state['frame'])
                        command['inference_ms']=(time.perf_counter()-inference_start)*1000
                        decision['command_forecast']=command
                        if args.command_execute:
                            direction={'left':-1,'right':1,'straight':0}.get(command.get('current'),0)
                            u=direction*abs(command['current_u']) if command.get('ready') and command['current_confidence']>=.5 else 0.
                            mask,capped=command_actuator.actuate(u)
                            decision['teacher_reference']=dict(u=decision['u'],mask=decision['mask'])
                            decision.update(u=u,mask=mask,mode='learned_command',steer_cap=capped,recovery=False,
                                            pulse_accumulator=command_actuator.accumulator,direction=command_actuator.direction)
                    before,after=reader.step_keys(decision['mask'],cfg.decision_frames,start_frame=state['frame'],
                                                 **({'allow_coast':True} if curve_controller or minimap_controller else {}))
                    entry=dict(decision,frame=before,frame_after=after['frame'],lap=state.get('lap'),cp=state.get('cp'),
                               terrainType=state.get('terrainType'),speed_raw=state.get('speed'),place=state.get('place'))
                    handle.write(json.dumps(entry,allow_nan=False)+'\n'); logs.append(entry)
                    if dashboard: dashboard.publish('driving',state=after,decision=entry,rgb=rgb)
                    if decision['consecutive_lost']>=120:
                        failure=('Local road unavailable; bounded minimap takeover expired' if decision.get('fusion') else
                                 'Curve reference unavailable' if curve_controller else 'Road invisible')+' for 120 consecutive decisions (480 emulator frames)'
                        break
                    if len(logs)%100==0:
                        print(f"decisions={len(logs)} lap={after.get('lap')} cp={after.get('cp')} lost={sum(not r['fresh'] for r in logs)}",flush=True)
                if not failure and thread.is_alive() and not result.get('report',{}).get('complete_race' if args.laps==3 else 'complete_lap'):
                    failure='automatic driving wall-clock time limit or recorder pending'
        except (OSError,ValueError,RuntimeError,KeyboardInterrupt) as error:
            failure=str(error) or type(error).__name__
        finally:
            reader.timeout=min(reader.timeout,3)
            try:
                reader.release(); released=True
            finally:
                reader.close(); stop.set()
                keep_finished_game=args.laps==3 and finish_seen and not args.close_on_finish
                if not keep_finished_game: mgba_launch.stop_owned_process(emulator_process)
                if emulator_log is not None: emulator_log.close()
        thread.join(timeout=15)
        if thread.is_alive():
            keep_finished_game=False
            mgba_launch.stop_owned_process(emulator_process)
            if dashboard: dashboard.publish('error',summary=dict(failure='Recorder did not stop'),force=True)
            common.write_json(output/'provenance/autodrive_summary.json',dict(complete_lap=False,failure='Recorder did not stop; archive is still unsealed',release_called=released))
            return 1
        report=result.get('report',{})
        complete=bool(report.get('complete_race' if args.laps==3 else 'complete_lap'))
        if not complete and keep_finished_game:
            keep_finished_game=False
            mgba_launch.stop_owned_process(emulator_process)
        if (runtime/'emulator.log').exists():
            shutil.copyfile(runtime/'emulator.log',output/'provenance/emulator.log')
        if not complete and not failure:
            failure=result.get('error') or '; '.join(report.get('reasons',[])) or 'incomplete lap'
        if complete:
            failure=None
        lap_logs=recorded_lap_decisions(logs,report)
        statistics=decision_summary([dict(r,actual_direction=0) for r in lap_logs or logs])
        for key in ('direction_agreement','recorded_turn_decisions','turn_direction_agreement','examples_disagree'):
            statistics.pop(key,None)
        seconds=report.get('emulator_seconds') if complete else None
        v8_reference=None if checkpoint and checkpoint.get('mode')=='time_trial' else 30.856808003013686
        per_lap=[]
        for lap_report in report.get('lap_reports',[]):
            subset=recorded_lap_decisions(logs,lap_report)
            per_lap.append(dict(lap_report,decisions=len(subset),lost_decisions=sum(not r['fresh'] for r in subset),
                longest_consecutive_lost=max((r['consecutive_lost'] for r in subset),default=0)))
        final=dict(status='complete' if complete else 'incomplete',complete_lap=complete and args.laps==1,
                   complete_race=complete and args.laps==3,target_laps=args.laps,lap_reports=per_lap,
                   finish_place=report.get('finish_place'),finish_time_raw=report.get('finish_time_raw'),failure=failure,
                   emulator_seconds=seconds,reference_v8_seconds=v8_reference,
                   delta_vs_v8_seconds=seconds-v8_reference if seconds is not None and v8_reference is not None and args.laps==1 else None,
                   perception_scope=('recorded race' if args.laps==3 else 'recorded lap') if lap_logs else 'all driver decisions (no completed range)',
                   all_driver_decisions=len(logs),release_called=released,**statistics,**archive_grass_fraction(output),source=source)
        common.write_json(output/'provenance/autodrive_summary.json',final)
        if dashboard: dashboard.publish(final['status'],summary=final,force=True)
        archive.seal_archive(output)
        print(json.dumps(final,indent=2),flush=True)
        return 0 if complete else 1
    finally:
        listener.close()
        release_and_close(reader)
        if not keep_finished_game: mgba_launch.stop_owned_process(emulator_process)
        if emulator_log is not None: emulator_log.close()


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True); p.add_argument('--race-id',required=True)
    p.add_argument('--split',choices=['train','val','test'],default='train')
    p.add_argument('--auto-menu',action='store_true'); p.add_argument('--config',type=Path); p.add_argument('--widths',type=Path)
    p.add_argument('--checkpoint',type=Path,help='Restore a verified countdown profile instead of navigating menus')
    p.add_argument('--close-on-finish',action='store_true',help='Close this owned emulator after a batch trial')
    p.add_argument('--command-model',type=Path,help='Show/log causal future Command forecasts alongside the rule driver')
    p.add_argument('--command-execute',action='store_true',help='Execute model current command/duty; future commands remain previews')
    p.add_argument('--road-tracker',action='store_true',help='Experimental visual ego-motion and temporal ground-road tracking')
    p.add_argument('--tracker-config',type=Path)
    p.add_argument('--curve-pid',action='store_true',help='Experimental geometric preview PID with confidence/curvature coasting')
    p.add_argument('--curve-pid-config',type=Path)
    p.add_argument('--minimap-asset',type=Path,help='Experimental known-course image-only minimap-guided control')
    p.add_argument('--minimap-config',type=Path)
    p.add_argument('--minimap-local',action='store_true',help='Local road steering with minimap speed preview and bounded takeover')
    p.add_argument('--steering-response',type=Path,help='Calibrated angular response for experimental speed/yaw-rate control')
    p.add_argument('--speed-config',type=Path)
    p.add_argument('--connect-timeout',type=float,default=600); p.add_argument('--max-seconds',type=float,default=600,
        help='Wall-clock budget after connection, including menu/recording; simulator time is reported separately')
    p.add_argument('--prepare-only',action='store_true')
    p.add_argument('--laps',type=int,choices=(1,3),default=1,help='1: one lap; 3: full Peach Circuit race from first crossing to finish')
    p.add_argument('--dashboard',action='store_true',help='Show a read-only live keys/perception window; retain final display')
    p.add_argument('--launch',action='store_true',help='Launch mGBA with --script; keep its finish screen after a validated three-lap race')
    p.add_argument('--emulator',type=Path,help='Configured executable; also archived as the actual launch binary with --launch')
    args=p.parse_args(argv)
    if args.checkpoint and args.auto_menu: p.error('--checkpoint and --auto-menu are mutually exclusive')
    if args.command_execute and not args.command_model: p.error('--command-execute requires --command-model')
    if args.road_tracker and args.command_model: p.error('Tracked road features require a separately trained Command model; do not reuse raw-feature weights')
    if args.tracker_config and not args.road_tracker: p.error('--tracker-config requires --road-tracker')
    if args.curve_pid and not args.road_tracker:p.error('--curve-pid requires --road-tracker')
    if args.curve_pid_config and not args.curve_pid:p.error('--curve-pid-config requires --curve-pid')
    if args.minimap_asset and (not args.road_tracker or args.curve_pid):p.error('--minimap-asset requires --road-tracker and cannot combine with --curve-pid')
    if args.minimap_config and not args.minimap_asset:p.error('--minimap-config requires --minimap-asset')
    if args.minimap_local and not args.minimap_asset:p.error('--minimap-local requires --minimap-asset')
    if args.steering_response and not args.minimap_local:p.error('--steering-response requires --minimap-local')
    if args.speed_config and not args.steering_response:p.error('--speed-config requires --steering-response')
    if not 0<args.connect_timeout<=600 or not 0<args.max_seconds<=1800:
        p.error('connect-timeout in (0,600], max-seconds in (0,1800]')
    try:
        return run(args)
    except (OSError,ValueError,RuntimeError) as error:
        p.error(str(error))


if __name__=='__main__': raise SystemExit(main())
