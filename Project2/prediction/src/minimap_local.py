"""Local road steering with minimap speed preview and bounded map takeover.

Only RGB-derived geometry and motion enter control. The supported reference is
a piecewise linear centre within an observed/inferred corridor, not a dynamics
rollout or a guarantee that the vehicle footprint stays inside the road.
"""
from dataclasses import replace
import math
import numpy as np
from . import bev
from .curve_pid import CurvePIDConfig,road_reference,PulseThrottle,FPS
from .minimap_control import MinimapFollower
from .road_follow import RoadFollower,RoadFollowConfig


def local_reference(perception,raw):
    config=CurvePIDConfig(min_confidence=.25,max_age_frames=8)
    ref=road_reference(perception,config,45000.)
    if not ref['valid']:return ref
    if perception.get('visual_offroad'):return dict(valid=False,reason='offroad_recovery')
    if ref['target'][1]<28000 or ref['sigma_su']>.3*ref['half_width']:
        return dict(valid=False,reason='short_or_uncertain')
    rows=ref['rows']
    if sum(r['age_frames']==0 for r in rows)<3:return dict(valid=False,reason='insufficient_current_support')
    # Compare at the same depth. A smooth but inconsistent history is not trusted.
    measurements=[]
    for r in raw.get('rows',[]):
        x,f=bev.screen_to_ground(r['centre'],r['y'])
        xr,_=bev.screen_to_ground(r['centre']+r['half_width'],r['y'])
        if np.isfinite(x) and np.isfinite(f) and xr>x:measurements.append((float(f),float(x),float(xr-x)))
    measurements.sort()
    if not raw.get('fresh') or len(measurements)<3:return dict(valid=False,reason='no_current_validation')
    mf,mx,mw=np.asarray(measurements).T
    matches=[r for r in rows if mf[0]<=r['ground_fwd']<=mf[-1] and r['age_frames']==0]
    if len(matches)<3:return dict(valid=False,reason='insufficient_overlap')
    disagreement=[abs(r['ground_lat']-np.interp(r['ground_fwd'],mf,mx))/np.interp(r['ground_fwd'],mf,mw) for r in matches]
    if np.percentile(disagreement,75)>.5:return dict(valid=False,reason='history_disagrees_with_current')
    planned=[]
    for row in rows:
        r=dict(row);x=r['ground_lat'];half=r['ground_half_width'];f=r['ground_fwd']
        # Keep the plan within the current corridor where it is actually visible.
        if mf[0]<=f<=mf[-1]:
            center=float(np.interp(f,mf,mx));half=float(np.interp(f,mf,mw))
            x=float(np.clip(x,center-.6*half,center+.6*half))
        r.update(ground_lat=x,ground_half_width=half,centre=float(bev.ground_to_screen(x,f)[0]))
        planned.append(r)
    f=np.array([r['ground_fwd'] for r in planned]);x=np.array([r['ground_lat'] for r in planned]);w=np.array([r['ground_half_width'] for r in planned])
    near,far=ref['near'][1],ref['target'][1]
    nx,fx=float(np.interp(near,f,x)),float(np.interp(far,f,x))
    nw,fw=float(np.interp(near,f,w)),float(np.interp(far,f,w))
    px,y=bev.ground_to_screen(fx,far)
    observation=dict(perception,fresh=True,e_lat=-nx/nw,e_head=math.atan2(fx-nx,far-near),target_offset=fx/fw,
                     target_id='local_supported_curve',target_row=float(y),confidence=ref['confidence'],
                     recovery_direction=None,control_target=dict(centre=float(px),y=float(y)),rows=planned)
    ref.update(observation=observation,planned_rows=planned,near=[nx,near],target=[fx,far],
               disagreement_p75=float(np.percentile(disagreement,75)),reason='supported_current_corridor')
    return ref


class LocalMinimapFollower(MinimapFollower):
    def __init__(self,asset,config=None,actuator_config=None,half_widths=None):
        super().__init__(asset,config,actuator_config,half_widths)
        # Near-road offset must remain influential when the far point swings
        # across the image during a bend. Legacy gains heavily favour far error.
        cfg=replace(actuator_config or RoadFollowConfig(),max_hold_decisions=0,k_lat=1.,k_look=1.2,k_d=.5)
        self.road=RoadFollower(cfg,half_widths);self.output_actuator=RoadFollower(cfg)
        self.speed_control=PulseThrottle(CurvePIDConfig(minimum_speed=self.config.minimum_speed))
        self.output_u=0.;self.mode=None;self.fallback_frames=0;self.output_frame=None

    def control(self,rgb,perception,raw,frame):
        if self.output_frame is not None and frame-self.output_frame!=4:
            self.road=RoadFollower(self.road.config,self.road.half_widths)
            self.output_actuator=RoadFollower(self.output_actuator.config)
            self.output_u=0.;self.mode=None;self.fallback_frames=0;self.speed_control.reset()
        self.output_frame=frame
        candidate=super().control(rgb,perception,raw,frame)
        mini=candidate['minimap'];ref=local_reference(perception,raw)
        source=ref['observation'] if ref['valid'] else dict(raw)
        if not ref['valid']:source['target_id']='local_raw_'+str(raw.get('target_row'))
        local=self.road.control(source,{'terrainType':4 if perception.get('visual_offroad') else 0})
        if local['fresh']:
            mode='hybrid_curve' if ref['valid'] else 'hybrid_rgb'
            requested=local['u'];self.fallback_frames=0
            display=dict(perception,**{k:v for k,v in source.items() if k not in ('tracking','map_rows')})
        else:
            self.fallback_frames+=4
            if mini.get('valid') and self.fallback_frames<=240:
                mode='hybrid_map';requested=candidate['u'];display=candidate['perception']
            else:mode='hybrid_lost';requested=0.;display=dict(perception,fresh=False,target_row=None)
        u=float(np.clip(requested,self.output_u-self.config.steer_rate*4/FPS,self.output_u+self.config.steer_rate*4/FPS))
        self.output_u=u;mask,capped=self.output_actuator.actuate(u)
        motion=perception.get('tracking',{}).get('motion',{})
        speed=perception.get('tracking',{}).get('speed_su_per_frame') if motion.get('valid') else mini.get('speed_su_per_frame')
        turn=abs(mini.get('preview_turn',0.))
        limit=max(self.config.minimum_speed,self.config.cruise_speed/(1+self.config.turn_slowdown*turn))
        restricted=turn>.35 or mode=='hybrid_map' or not mini.get('valid')
        if mode=='hybrid_map' or not mini.get('valid'):limit=self.config.minimum_speed
        throttle=self.speed_control.command(speed,limit,restricted)
        mask=(mask&~1)|int(throttle['accelerating'])
        if mode=='hybrid_lost':
            mask=0;u=0.;self.output_u=0.;self.speed_control.reset()
            display.pop('control_target',None)
            throttle.update(accelerating=False,throttle_duty=0.,throttle_reason='no_supported_reference')
        mini['local_weight']=1. if local['fresh'] else 0.
        self.mode=mode
        result=dict(candidate,perception=display,raw_perception=raw,mode=mode,mask=mask,u=u,
                    fresh=local['fresh'] or (mode=='hybrid_map' and mini.get('marker_age_frames')==0),
                    usable=mode!='hybrid_lost',consecutive_lost=self.fallback_frames//4 if mode=='hybrid_lost' else 0,
                    direction=self.output_actuator.direction,pulse_accumulator=self.output_actuator.accumulator,steer_cap=capped,
                    recovery=local.get('recovery',False),
                    fusion=dict(reference_valid=ref['valid'],reference_reason=ref['reason'],fallback_frames=self.fallback_frames,
                                local_u=local['u'],map_u=candidate['u'],steering_source=mode,
                                reference_target=ref.get('target'),planned_rows=ref.get('planned_rows',[])),
                    pid=dict(reference=dict(valid=mode!='hybrid_lost',reason=mode),**throttle))
        if local['fresh']:
            result.update({k:local[k] for k in ('e_lat','e_head','target_offset','error','derivative','confidence','filtered')})
        return result
