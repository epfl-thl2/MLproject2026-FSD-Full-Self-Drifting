"""Controlled steering pulses from one verified straight-road state.

Privileged speed/camera measurements are used ONLY for offline plant calibration.
No memory writes, and no pose/speed telemetry is added to the driving policy.
"""
import argparse,json,math,socket,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
import numpy as np
from Project2.prediction.control.launch_road import ROOT,PINNED
from Project2.prediction.src import mgba_launch,recording_archive as archive,bev
from Project2.prediction.src.branch_probe import lua_literal
from Project2.SupervisedLearning.src import common

LUA=r'''
local cfg=@CFG@
@JSON@
local sock=assert(socket.connect(cfg.host,cfg.port))
local ids={};local phase='load';local index=1;local step=0;local ready=0;local prep=0;local loading=false;local expected=nil
local output='';local offset=1;local reads={}
local function emit(r) output=output..json(r)..'\n' end
local function flush()
 if output=='' then return end
 local last,err=sock:send(output,offset)
 if not last then if err~=socket.ERRORS.AGAIN then error(tostring(err)) end;return end
 offset=last+1;if offset>#output then output='';offset=1 end
end
local function signed32(addr) local v=emu:read32(addr);if v>=2147483648 then v=v-4294967296 end;return v end
local function sample()
 local b=0x03003668
 return {frame=emu:currentFrame(),speed=emu:read16(cfg.speed),terrain=emu:read16(cfg.terrain),keys=emu:getKeys(),
         h={-signed32(b+0x64),-signed32(b+0x70)},right={signed32(b+0x5c),signed32(b+0x68)},reads=reads}
end
local function finish()
 emu:setKeys(0);for _,id in ipairs(ids) do callbacks:remove(id) end;sock:close()
end
local function tick()
 flush();if phase=='done' then if output=='' then finish() end;return end
 local spec=cfg.cases[index]
 if phase=='load' then
  if output~='' then return end
  loading=true;assert(emu:loadStateFile(cfg.state,31));loading=false
  expected=emu:currentFrame()+1;phase='prepare';ready=0;prep=0;reads={};return
 end
 if emu:currentFrame()~=expected then error('frame_gap') end;expected=expected+1
 if phase=='prepare' then
  prep=prep+1
  if math.abs(emu:read16(cfg.speed)-spec.speed)<25 then ready=ready+1 else ready=0 end
  if prep>200 then error('speed_not_reached') end
  if ready>=8 then
   step=0;phase='run';reads={}
   emu:screenshot(cfg.directory..'/'..index..'_start.png')
   emit({type='start',case=index,spec=spec,sample=sample()})
  end
 elseif phase=='run' then
  step=step+1;emit({type='step',case=index,step=step,sample=sample()});reads={}
  if step==48 then
   emu:screenshot(cfg.directory..'/'..index..'_end.png')
   index=index+1;phase='load'
   if index>#cfg.cases then phase='done';emit({type='done'}) end
  end
 end
end
ids[#ids+1]=callbacks:add('keysRead',function()
 local mask=0
 if phase=='prepare' or phase=='run' then
  local spec=cfg.cases[index]
  if emu:read16(cfg.speed)<spec.speed then mask=1 end
  if phase=='run' and step<spec.frames then mask=mask+(spec.direction==1 and 16 or spec.direction==-1 and 32 or 0) end
 end
 emu:setKeys(mask);reads[#reads+1]={frame=emu:currentFrame(),mask=mask}
end)
ids[#ids+1]=callbacks:add('frame',function()
 local ok,err=pcall(tick)
 if not ok then emit({type='error',reason=tostring(err)});phase='done';emu:setKeys(0) end
end)
ids[#ids+1]=callbacks:add('reset',function() if not loading then emit({type='error',reason='external_reset'});phase='done' end end)
'''


def analyze(output):
    rows=[json.loads(s) for s in (output/'samples.jsonl').read_text().splitlines()]
    cases=[]
    for start in [r for r in rows if r['type']=='start']:
        steps=[r for r in rows if r.get('case')==start['case'] and r['type']=='step']
        h0=np.array(start['sample']['h'],float);h0/=np.linalg.norm(h0)
        right=np.array(start['sample']['right'],float);right/=np.linalg.norm(right)
        samples=[start['sample']]+[r['sample'] for r in steps]
        angles=np.unwrap([math.atan2(np.array(s['h'])@right,np.array(s['h'])@h0) for s in samples])
        velocity=np.diff(angles)
        spec=start['spec'];n=spec['frames']
        cases.append(dict(case=start['case'],**spec,speeds=[s['speed'] for s in samples],
                          yaw=angles.tolist(),yaw_rate=velocity.tolist(),
                          on_road=all(s['terrain']!=4 for s in samples),
                          complete=len(steps)==48,actual_masks=[s['keys'] for s in samples],
                          yaw_at_release_deg=float(np.degrees(angles[n])),
                          yaw_final_deg=float(np.degrees(angles[-1])),
                          post_release_yaw_deg=float(np.degrees(angles[-1]-angles[n]))))
    report=dict(scope='Controlled same-anchor calibration. Raw speed feedback holds each target during probing; camera matrix is offline measurement only.',
                completed=any(r['type']=='done' for r in rows),errors=[r for r in rows if r['type']=='error'],cases=cases)
    (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(dict(completed=report['completed'],errors=report['errors'],cases=[{k:r[k] for k in ('speed','direction','frames','on_road','yaw_at_release_deg','post_release_yaw_deg')} for r in cases]),indent=2))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    source=ROOT/'Project2/prediction/prediction_data/minimap_local_race08'
    if not archive.verify_archive(source)['passed']:raise ValueError('Damaged source')
    anchor=json.loads((source/'anchors_all.json').read_text(encoding='utf-8'))['anchors'][0]
    state=source/anchor['state_path']
    listener=socket.socket();listener.bind(('127.0.0.1',0));listener.listen(1);listener.settimeout(45)
    cases=[dict(speed=s,direction=d,frames=n) for s in (250,450,650,850) for d,n in [(0,0),(-1,4),(1,4),(-1,8),(1,8),(-1,16),(1,16)]]
    cfg=dict(host='127.0.0.1',port=listener.getsockname()[1],state=state.as_posix(),directory=out.as_posix(),cases=cases,
             speed=common.rl_config.MEMORY_FIELDS['speed'][0],terrain=common.rl_config.MEMORY_FIELDS['terrainType'][0])
    template=(ROOT/'Project2/prediction/src/branch_probe.lua').read_text(encoding='utf-8')
    encoder=template[template.index('local function quote'):template.index('function probe.stop')]
    script=out/'probe.lua';script.write_text(LUA.replace('@CFG@',lua_literal(cfg)).replace('@JSON@',encoder),encoding='utf-8')
    (out/'config.json').write_text(json.dumps(dict(**cfg,source_integrity_sha256=archive.sha256(source/'integrity.json'),state_sha256=archive.sha256(state)),indent=2))
    (out/'calibrate_steering.py').write_text(Path(__file__).read_text(encoding='utf-8'),encoding='utf-8')
    proc=None
    try:
        with (out/'emulator.log').open('w') as log:
            proc=mgba_launch.launch_script(PINNED,ROOT/'emulator/Mario Kart - Super Circuit (USA).gba',script,log)
            connection,_=listener.accept();connection.settimeout(180)
            with connection,connection.makefile('r',encoding='utf-8') as lines,(out/'samples.jsonl').open('w',encoding='utf-8',buffering=1) as saved:
                for line in lines:
                    saved.write(line);row=json.loads(line)
                    if row['type']=='start':print('probe',row['case'],row['spec'],flush=True)
                    if row['type'] in ('done','error'):break
    finally:
        mgba_launch.stop_owned_process(proc);listener.close()
    analyze(out)


if __name__=='__main__':main()
