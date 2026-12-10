"""Image-only, speed-aware path tracking with a calibrated yaw-rate servo.

The inner controller predicts 12 frames of angular response over {-1,0,+1}
commands. This models camera yaw only, not a full vehicle-dynamics MPC.
"""
from dataclasses import dataclass,asdict
from itertools import product
from pathlib import Path
import json,math
import numpy as np
from . import bev
from .minimap_local import LocalMinimapFollower
from .curve_pid import PulseThrottle,CurvePIDConfig,FPS


@dataclass(frozen=True)
class SpeedControlConfig:
    lookahead_seconds:float=1.25
    lookahead_min:float=28000.
    lookahead_max:float=50000.
    near_weight:float=.2
    cruise_speed:float=750.
    minimum_speed:float=350.
    lateral_accel:float=6.
    rate_tau:float=.10
    observer_gain:float=.6
    reverse_penalty:float=.12

    def __post_init__(self):
        if not all(math.isfinite(v) and v>0 for v in asdict(self).values()):raise ValueError('Invalid speed policy')
        if not (0<self.near_weight<.5 and 20000<=self.lookahead_min<=self.lookahead_max<=55000 and
                0<self.observer_gain<=1 and 100<=self.minimum_speed<=450<=self.cruise_speed<=1050):raise ValueError('Invalid speed policy limits')


class YawRateServo:
    def __init__(self,model,gain=.6,reverse_penalty=.12):
        self.model=model;self.gain=gain;self.reverse_penalty=reverse_penalty;self.reset()

    def reset(self):
        self.rate=0.;self.queue=[0]*int(self.model['delay_frames']);self.predicted_mean=0.;self.last_action=0;self.frame=None

    def simulate(self,rate,queue,action):
        queue=list(queue);rates=[]
        for _ in range(4):
            queue.append(action);u=queue.pop(0)
            if u:rate+=self.model['accel_rad_per_frame2']*u
            else:rate=math.copysign(max(0.,abs(rate)-self.model['coast_drag_rad_per_frame2']),rate)
            rate=float(np.clip(rate,-.04,.04));rates.append(rate)
        return rate,queue,float(np.mean(rates))

    def observe(self,motion,frame):
        if self.frame is not None and frame-self.frame!=4:self.reset()
        self.frame=frame
        measured=None
        if motion.get('valid') and math.isfinite(motion.get('d_yaw',float('nan'))):
            measured=motion['d_yaw']/4
            innovation=float(np.clip(measured-self.predicted_mean,-.015,.015))
            self.rate=float(np.clip(self.rate+self.gain*innovation,-.035,.035))
        return measured

    def choose(self,target):
        scale=self.model['max_target_rate_rad_per_frame'];best=None
        for actions in product((0,-1,1),repeat=3):
            rate=self.rate;queue=self.queue;last=self.last_action;cost=0.
            for action in actions:
                rate,queue,average=self.simulate(rate,queue,action)
                cost+=((average-target)/scale)**2+.015*(action!=last)+.005*abs(action)
                cost+=self.reverse_penalty*(action*last==-1)
                last=action
            cost+=.4*((rate-target)/scale)**2
            if best is None or cost<best[0]:best=(cost,actions[0])
        return best[1]

    def commit(self,action):
        self.rate,self.queue,self.predicted_mean=self.simulate(self.rate,self.queue,action)
        self.last_action=action


def reference_points(decision,distance):
    rows=decision.get('fusion',{}).get('planned_rows',[])
    if rows:
        values=[(r['ground_fwd'],r['ground_lat']) for r in rows]
    else:
        values=[]
        for r in decision.get('raw_perception',{}).get('rows',[]):
            if r.get('confidence',0)<.4:continue
            x,f=bev.screen_to_ground(r['centre'],r['y'])
            if np.isfinite(x) and np.isfinite(f):values.append((float(f),float(x)))
    values=sorted((f,x) for f,x in values if 5000<=f<=65000)
    if len(values)<3:return None
    f,x=np.asarray(values).T
    near=float(np.clip(17000.,f[0],f[-1]));far=float(np.clip(distance,f[0],f[-1]))
    if far-near<4500:return None
    return [float(np.interp(near,f,x)),near],[float(np.interp(far,f,x)),far]


class SpeedAwareFollower(LocalMinimapFollower):
    def __init__(self,asset,config=None,actuator_config=None,half_widths=None,*,response,policy=None):
        super().__init__(asset,config,actuator_config,half_widths)
        self.policy=policy or SpeedControlConfig()
        self.response=json.loads(Path(response).read_text(encoding='utf-8')) if isinstance(response,(str,Path)) else response
        for key in ('accel_rad_per_frame2','coast_drag_rad_per_frame2','max_target_rate_rad_per_frame'):
            if not 0<self.response[key]<.1:raise ValueError('Invalid response model')
        if self.response['delay_frames'] not in range(5):raise ValueError('Invalid model delay')
        self.servo=YawRateServo(self.response,self.policy.observer_gain,self.policy.reverse_penalty)
        self.rate_target=0.;self.preview=None;self.target_speed=None;self.policy_frame=None
        self.ready=False;self.moving_frames=0
        self.pulse=PulseThrottle(CurvePIDConfig(minimum_speed=self.policy.minimum_speed,cruise_speed=1050.))

    def control(self,rgb,perception,raw,frame):
        d=super().control(rgb,perception,raw,frame);c=self.policy
        if self.policy_frame is not None and frame-self.policy_frame!=4:
            self.rate_target=0.;self.preview=None;self.target_speed=None;self.pulse.reset()
            self.ready=False;self.moving_frames=0
        self.policy_frame=frame
        motion=perception.get('tracking',{}).get('motion',{})
        measured=self.servo.observe(motion,frame)
        speed=d.get('pid',{}).get('visual_speed_su_per_frame')
        valid_speed=speed is not None and math.isfinite(speed) and 0<=speed<=1400
        speed=float(speed) if valid_speed else c.minimum_speed
        if not self.ready:
            self.moving_frames=self.moving_frames+4 if valid_speed and motion.get('valid') and speed>=150 else 0
            self.ready=self.moving_frames>=12
            if not self.ready:
                action=1 if d['mask']&16 else -1 if d['mask']&32 else 0
                self.servo.commit(action)
                d['rate_control']=dict(active=False,reason='startup_motion_warmup',measured_rate=measured)
                return d
        desired=float(np.clip(speed*FPS*c.lookahead_seconds,c.lookahead_min,c.lookahead_max))
        self.preview=desired if self.preview is None else float(np.clip(desired,self.preview-2000,self.preview+2000))
        points=reference_points(d,self.preview) if d['mode'] in ('hybrid_curve','hybrid_rgb') else None
        if points is None:
            action=1 if d['mask']&16 else -1 if d['mask']&32 else 0
            self.servo.commit(action);self.rate_target=0.
            d['rate_control']=dict(active=False,reason='local_reference_unavailable',measured_rate=measured)
            return d
        near,far=points
        def curvature(p):return 2*p[0]/(p[0]**2+p[1]**2)
        kappa=c.near_weight*curvature(near)+(1-c.near_weight)*curvature(far)
        desired_rate=speed*kappa
        maximum=self.response['max_target_rate_rad_per_frame']
        desired_rate=float(np.clip(desired_rate,-maximum,maximum))
        alpha=(4/FPS)/(c.rate_tau+4/FPS)
        self.rate_target+=alpha*(desired_rate-self.rate_target)
        action=self.servo.choose(self.rate_target)
        estimated_rate=self.servo.rate;self.servo.commit(action)
        mini=d['minimap'];map_curvature=abs(mini.get('preview_turn',0.))/(9*mini.get('su_per_pixel',5400.))
        curve=max(map_curvature,abs(kappa),1e-7)
        speed_limit=min(c.cruise_speed,math.sqrt(c.lateral_accel/curve),.8*maximum/max(abs(kappa),1e-7))
        speed_limit=max(c.minimum_speed,speed_limit)
        if not valid_speed or not mini.get('valid'):speed_limit=c.minimum_speed
        self.target_speed=speed_limit if self.target_speed is None else float(np.clip(speed_limit,self.target_speed-45,self.target_speed+20))
        throttle=self.pulse.command(speed if valid_speed else None,self.target_speed,True)
        mask=(16 if action>0 else 32 if action<0 else 0)|int(throttle['accelerating'])
        display=dict(d['perception']);px,y=bev.ground_to_screen(*far)
        display.update(fresh=True,target_row=float(y),control_target=dict(centre=float(px),y=float(y)))
        d.update(perception=display,mask=mask,u=self.rate_target/maximum,direction=action,pulse_accumulator=0.,steer_cap=False,
                 mode='speed_curve' if d['mode']=='hybrid_curve' else 'speed_rgb',
                 pid=dict(reference=dict(valid=True,reason='speed_yaw_rate'),**throttle),
                 rate_control=dict(active=True,desired_rate=self.rate_target,unfiltered_rate=speed*kappa,measured_rate=measured,
                                   estimated_rate=estimated_rate,predicted_next_rate=self.servo.rate,action=action,
                                   lookahead=self.preview,near=near,target=far,curvature=kappa,
                                   rate_limited=abs(speed*kappa)>maximum,model_delay_frames=self.response['delay_frames']))
        return d
