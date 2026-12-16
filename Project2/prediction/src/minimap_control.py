"""Experimental minimap-guided preview control with local RGB correction."""
from dataclasses import dataclass,asdict
import math
import numpy as np
from .minimap import CourseMap,MinimapTracker,wrap
from .road_follow import RoadFollower,RoadFollowConfig
from .curve_pid import PulseThrottle,CurvePIDConfig,FPS
from . import bev


@dataclass(frozen=True)
class MinimapControlConfig:
    lookahead_pixels:float=7.
    kp:float=2.6
    kd:float=.08
    steer_rate:float=6.
    local_weight:float=.15
    cruise_speed:float=650.
    minimum_speed:float=350.
    turn_slowdown:float=1.5

    def __post_init__(self):
        if not all(math.isfinite(v) and v>=0 for v in asdict(self).values()):raise ValueError('Invalid minimap control config')
        if not 3<=self.lookahead_pixels<=16 or not 0<=self.local_weight<=.5 or not 0<self.minimum_speed<=450 or self.cruise_speed<self.minimum_speed:
            raise ValueError('Invalid minimap control limits')


class MinimapFollower:
    def __init__(self,asset,config=None,actuator_config=None,half_widths=None):
        self.config=config or MinimapControlConfig();self.course=CourseMap(asset);self.tracker=MinimapTracker(self.course)
        self.actuator=RoadFollower(actuator_config or RoadFollowConfig());self.local=RoadFollower(actuator_config or RoadFollowConfig(),half_widths)
        self.throttle=PulseThrottle(CurvePIDConfig(minimum_speed=self.config.minimum_speed,cruise_speed=max(1050.,self.config.cruise_speed)))
        self.previous_error=None;self.filtered_derivative=0.;self.last_u=0.;self.lost=0;self.previous_frame=None

    def control(self,rgb,perception,raw,frame):
        c=self.config;dt=4/FPS
        if self.previous_frame is not None and frame-self.previous_frame!=4:
            self.previous_error=None;self.last_u=0.;self.filtered_derivative=0.;self.throttle.reset()
            self.actuator.accumulator=0.;self.actuator.direction=0;self.actuator.steer_run=0
        self.previous_frame=frame
        tracking=perception.get('tracking',{});motion=tracking.get('motion',{})
        mini=self.tracker.update(rgb,frame,motion)
        mini['course_path']=self.course.path[::4].tolist()
        local=self.local.control(raw,{'terrainType':4 if perception.get('visual_offroad') else 0})
        if not mini['valid']:
            self.previous_error=None
            if local['usable']:
                self.lost=0
                speed=tracking.get('speed_su_per_frame') if motion.get('valid') else None
                throttle=self.throttle.command(speed,c.minimum_speed,True)
                local['mask']=(local['mask']&~1)|int(throttle['accelerating'])
                local.update(mode='minimap_local_fallback',minimap=mini,pid=dict(reference=dict(valid=True,reason='local_fallback'),**throttle))
                self.last_u=local['u'];return local
            self.lost+=1;self.last_u=0.;self.throttle.reset()
            local.update(mask=0,u=0.,mode='minimap_lost',consecutive_lost=self.lost,usable=False,minimap=mini)
            return local
        self.lost=0
        position=np.asarray(mini['position']);target=self.course.point(mini['s']+c.lookahead_pixels)
        vector=target-position
        bearing=math.atan2(vector[1],vector[0]);error=wrap(bearing-mini['heading'])
        derivative=wrap(error-self.previous_error)/dt if self.previous_error is not None else 0.
        self.previous_error=error
        self.filtered_derivative+=dt/(.14+dt)*(derivative-self.filtered_derivative)
        map_u=float(np.clip(c.kp*error+c.kd*self.filtered_derivative,-1.,1.))
        both=sum('left' in r and 'right' in r for r in raw.get('rows',[]) if r['y']<=104)
        weight=c.local_weight if raw.get('fresh') and both>=2 and raw.get('confidence',0)>.65 else 0.
        requested=(1-weight)*map_u+weight*local['u']
        u=float(np.clip(requested,self.last_u-c.steer_rate*dt,self.last_u+c.steer_rate*dt));self.last_u=u
        mask,capped=self.actuator.actuate(u)
        speed=tracking.get('speed_su_per_frame') if motion.get('valid') else mini['speed_su_per_frame']
        turn=abs(mini['preview_turn'])
        speed_limit=max(c.minimum_speed,c.cruise_speed/(1+c.turn_slowdown*turn))
        restricted=turn>.35 or mini['marker_age_frames']>0 or abs(mini['cross_track_pixels'])>2.5
        throttle=self.throttle.command(speed,speed_limit,restricted)
        mask=(mask&~1)|int(throttle['accelerating'])
        d=vector*self.course.scale
        forward=np.array([math.cos(mini['heading']),math.sin(mini['heading'])]);right=np.array([-forward[1],forward[0]])
        target_lat=float(d@right);target_fwd=float(d@forward)
        mini.update(target=target.tolist(),target_ground=[target_lat,target_fwd],target_bearing_error=error,map_u=map_u,local_weight=weight)
        display=dict(perception)
        # Project only points in front of the kart. No map ribbon is called an observed edge.
        rows=[]
        for point in mini['preview']:
            if point['fwd']<=0:continue
            px,y=bev.ground_to_screen(point['lat'],point['fwd'])
            if math.isfinite(px) and math.isfinite(y) and 72<=y<=148:
                rows.append(dict(y=float(y),centre=float(px),half_width=50.,confidence=mini['confidence'],visibility='map_prior',
                                 ground_lat=point['lat'],ground_fwd=point['fwd'],ground_half_width=10800.,age_frames=mini['marker_age_frames']))
        display.update(rows=rows,fresh=False,target_row=None,target_offset=error,confidence=mini['confidence'])
        display.pop('control_target',None)
        if target_fwd>0:
            px,y=bev.ground_to_screen(target_lat,target_fwd)
            if math.isfinite(px) and math.isfinite(y):
                display.update(fresh=True,target_row=float(y),control_target=dict(centre=float(px),y=float(y)))
        return dict(perception=display,raw_perception=raw,minimap=mini,fresh=mini['marker_age_frames']==0,usable=True,
                    mode='minimap_guided',consecutive_lost=0,filtered=None,confidence=mini['confidence'],
                    e_lat=mini['cross_track_pixels'],e_head=mini['heading_error'],target_offset=error,
                    error=error,derivative=self.filtered_derivative,u=u,mask=mask,recovery=False,
                    direction=self.actuator.direction,pulse_accumulator=self.actuator.accumulator,steer_cap=capped,
                    pid=dict(reference=dict(valid=True,reason='minimap_preview'),p=c.kp*error,i=0.,d=c.kd*self.filtered_derivative,
                             feedforward=0.,map_speed_su_per_frame=mini['speed_su_per_frame'],**throttle))
