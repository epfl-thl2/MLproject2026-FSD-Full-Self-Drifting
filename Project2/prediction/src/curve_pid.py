"""Experimental preview PID from supported, smoothed kart-relative road geometry.

Pure RGB inputs only. Units are game ground SU, seconds and normalized button
duty, NOT vehicle metres or steering angles. Gains require closed-loop testing.
"""
from dataclasses import dataclass, asdict
import math
import numpy as np
from . import bev
from .road_follow import RoadFollower, RoadFollowConfig

FPS = 59.7275


@dataclass(frozen=True)
class CurvePIDConfig:
    kp: float = 1.7
    ki: float = .02
    kd: float = .10
    near_weight: float = .12
    heading_weight: float = .20
    curvature_gain: float = .35
    derivative_tau: float = .14
    steer_rate: float = 5.
    integral_limit: float = .5
    lookahead_seconds: float = .85
    lookahead_min: float = 35000.
    lookahead_max: float = 50000.
    lookahead_rate: float = 45000.
    near_distance: float = 17000.
    min_confidence: float = .18
    integral_confidence: float = .65
    max_age_frames: int = 20
    cruise_speed: float = 1050.
    turn_speed_min: float = 450.
    curvature_slowdown: float = 1.8
    coast_on_uncertain: bool = True
    minimum_speed: float = 350.
    speed_hysteresis: float = 60.
    throttle_hold_duty: float = .35
    throttle_boost_duty: float = .75
    throttle_unknown_duty: float = .25
    throttle_speed_gain: float = 1.2
    creep_steer_limit: float = .5

    def __post_init__(self):
        if not all(math.isfinite(v) and v>=0 for v in asdict(self).values()):
            raise ValueError('Invalid curve PID parameters')
        if not (0 < self.min_confidence < .6 and self.min_confidence < self.integral_confidence <= 1 and
                10000 <= self.lookahead_min <= self.lookahead_max <= 55000 and
                4 <= self.max_age_frames <= 24 and self.steer_rate > 0 and
                0 < self.turn_speed_min <= self.cruise_speed and self.derivative_tau > 0):
            raise ValueError('Invalid curve PID limits')
        if not (0<self.minimum_speed<=self.turn_speed_min and 0<self.speed_hysteresis<self.minimum_speed
                and 0<self.throttle_hold_duty<self.throttle_boost_duty<1
                and 0<self.throttle_unknown_duty<=self.throttle_boost_duty
                and 0<self.creep_steer_limit<=1):
            raise ValueError('Invalid minimum-speed/pulse-throttle limits')


class PulseThrottle:
    """Feedback speed target -> pulse-density A commands on the four-frame clock."""
    def __init__(self,config):
        self.config=config
        self.reset()

    def reset(self):
        self.accumulator=0.
        self.boost=False

    def command(self,speed,target,restricted=False):
        c=self.config
        target=float(np.clip(target,c.minimum_speed,c.cruise_speed))
        if not restricted:
            # Preserve the prior cruising/curvature-speed policy. Pulse feedback
            # is reserved for reduced-speed operation, not a new cruise controller.
            self.boost=False
            duty=0. if speed is not None and speed>target else 1.
            reason='normal_speed_limit'
        elif speed is None:
            self.boost=False
            duty=c.throttle_unknown_duty
            reason='visual_speed_unknown'
        elif speed>=target+c.speed_hysteresis:
            self.boost=False
            duty=0.
            reason='above_target_band'
        else:
            if speed<c.minimum_speed-c.speed_hysteresis:self.boost=True
            elif speed>c.minimum_speed+c.speed_hysteresis:self.boost=False
            if self.boost:
                duty=c.throttle_boost_duty
                reason='minimum_speed_boost'
            else:
                duty=float(np.clip(c.throttle_hold_duty+c.throttle_speed_gain*(target-speed)/target,
                                   0.,c.throttle_boost_duty))
                reason='speed_feedback'
        if duty==0:self.accumulator=0.
        else:self.accumulator+=duty
        pressed=self.accumulator>=1.-1e-9
        if pressed:self.accumulator=max(0.,self.accumulator-1.)
        return dict(accelerating=bool(pressed),throttle_duty=float(duty),
                    throttle_accumulator=float(self.accumulator),throttle_reason=reason,
                    minimum_speed_su_per_frame=c.minimum_speed,target_speed_su_per_frame=target,
                    low_speed_boost=bool(self.boost),visual_speed_su_per_frame=speed)


def creep_reference(perception):
    """Fresh visible road can support low-speed steering when the full curve cannot.

Never interpret a predicted ribbon as a fresh boundary or extrapolate an old
turn after all evidence disappears. This does not assert a complete road curve.
"""
    if (not perception.get('fresh') or perception.get('visual_offroad',False) or
        perception.get('tracking',{}).get('mode') not in ('current_priority','raw_fallback')):
        return None
    rows=[r for r in perception.get('rows',[]) if 84<=r['y']<=104 and
          r.get('age_frames',0)==0 and r.get('confidence',0)>=.4 and
          ('left' in r or 'right' in r)]
    offset=perception.get('target_offset')
    if len(rows)<2 or offset is None or not np.isfinite(offset) or abs(offset)>1.5:return None
    return dict(target_offset=float(offset),confidence=float(min(r['confidence'] for r in rows)),
                source='fresh_visible_edges_only',rows=len(rows))


def road_reference(perception, config, requested_distance):
    """One contiguous supported segment; never extrapolate to the hidden kart origin."""
    tracking=perception.get('tracking',{})
    if not tracking.get('curve',{}).get('enabled'):
        return dict(valid=False,reason='curve_disabled')
    source=perception.get('map_rows',[])
    groups=[];group=[]
    for row in sorted(source,key=lambda r:r['ground_fwd']):
        valid=(row['confidence']>=config.min_confidence and row['age_frames']<=config.max_age_frames
               and all(np.isfinite(row[k]) for k in ('ground_lat','ground_fwd','ground_half_width','sigma_su')))
        if not valid:
            if group:groups.append(group);group=[]
            continue
        if group and (row.get('curve_segment')!=group[-1].get('curve_segment') or
                      not 0<row['ground_fwd']-group[-1]['ground_fwd']<=4650):
            groups.append(group);group=[]
        group.append(row)
    if group:groups.append(group)
    groups=[g for g in groups if len(g)>=4 and g[-1]['ground_fwd']-g[0]['ground_fwd']>=6000
            and g[0]['ground_fwd']<=25000 and g[-1]['ground_fwd']>=17000]
    if not groups:return dict(valid=False,reason='insufficient_supported_curve')
    # Prefer support near the kart; do not jump across an occluded gap to a remote fragment.
    rows=min(groups,key=lambda g:(g[0]['ground_fwd'],-g[-1]['ground_fwd']))
    f=np.array([r['ground_fwd'] for r in rows]);x=np.array([r['ground_lat'] for r in rows])
    width=float(tracking.get('normal_half_width_su',10800.))
    if not np.isfinite(width) or width<=0:return dict(valid=False,reason='invalid_width')
    near=float(np.clip(config.near_distance,f[0],f[-1]))
    far=float(np.clip(requested_distance,f[0],f[-1]))
    if far-near<4500:return dict(valid=False,reason='short_preview')
    def at(q):
        # Local quadratic fit gives a stable tangent and curvature of the existing curve.
        ids=np.argsort(np.abs(f-q))[:min(9,len(f))]
        z=(f[ids]-q)/10000.
        weights=np.sqrt([rows[i]['confidence'] for i in ids])
        coefficients=np.polynomial.polynomial.polyfit(z,x[ids]/width,2,w=weights)
        slope=coefficients[1]*width/10000.
        curvature=2*coefficients[2]*width/(10000.**2)/(1+slope*slope)**1.5
        residual=float(np.sqrt(np.mean((np.polynomial.polynomial.polyval(z,coefficients)*width-x[ids])**2)))
        return slope,float(curvature),residual
    slope,_,near_residual=at(near)
    _,curvature,far_residual=at(far)
    if max(near_residual,far_residual)>.22*width:
        return dict(valid=False,reason='inconsistent_curve_fit')
    near_x=float(np.interp(near,f,x));far_x=float(np.interp(far,f,x))
    relevant=[r for r in rows if near-1500<=r['ground_fwd']<=far+1500]
    confidence=float(min(r['confidence'] for r in relevant))
    age=float(max(r['age_frames'] for r in relevant))
    sigma=float(max(r['sigma_su'] for r in relevant))
    return dict(valid=True,reason='supported',near=[near_x,near],target=[far_x,far],half_width=width,
                # This is a supported preview offset, not a fabricated origin cross-track error.
                near_offset=near_x/width,target_offset=far_x/width,heading=math.atan(slope),
                curvature=curvature,pursuit_curvature=2*far_x/(far_x**2+far**2),
                confidence=confidence,age_frames=age,sigma_su=sigma,fit_residual_su=max(near_residual,far_residual),
                segment=rows[0].get('curve_segment',0),rows=rows)


class CurvePIDFollower:
    def __init__(self,config=None,actuator_config=None):
        self.config=config or CurvePIDConfig()
        self.actuator=RoadFollower(actuator_config or RoadFollowConfig())
        self.throttle=PulseThrottle(self.config)
        self.previous_frame=None;self.previous_error=None;self.previous_near=None;self.previous_far=None
        self.derivative=0.;self.integral=0.;self.last_u=0.;self.lost=0;self.lookahead=None

    def reset(self):
        self.previous_error=None;self.previous_near=None;self.previous_far=None
        self.derivative=0.;self.integral=0.;self.last_u=0.;self.lookahead=None
        self.actuator.accumulator=0.;self.actuator.direction=0
        self.actuator.steer_run=0;self.actuator.last_mask=0
        self.throttle.reset()

    def control(self,perception,frame):
        c=self.config;gap=frame-self.previous_frame if self.previous_frame is not None else 4
        reset=gap!=4 or perception.get('tracking',{}).get('reinitialized',False)
        if reset:self.reset()
        self.previous_frame=frame;dt=4/FPS
        tracking=perception.get('tracking',{});motion=tracking.get('motion',{})
        speed=tracking.get('speed_su_per_frame') if motion.get('valid') else None
        if speed is not None and (not np.isfinite(speed) or speed<0):speed=None
        desired=float(np.clip(speed*FPS*c.lookahead_seconds,c.lookahead_min,c.lookahead_max)) if speed is not None else c.lookahead_min
        self.lookahead=desired if self.lookahead is None else float(np.clip(desired,self.lookahead-c.lookahead_rate*dt,self.lookahead+c.lookahead_rate*dt))
        ref=road_reference(perception,c,self.lookahead)
        display=dict(perception)
        if not ref['valid']:
            creep=creep_reference(perception)
            if creep is not None:
                # Reset D/I, but keep pulse phase and steering continuity while
                # new visible evidence supports moving slowly to regain a curve.
                self.previous_error=None;self.previous_near=None;self.previous_far=None
                self.derivative=0.;self.integral=0.;self.lost=0
                requested=float(np.clip(creep['target_offset'],-c.creep_steer_limit,c.creep_steer_limit))
                u=float(np.clip(requested,self.last_u-c.steer_rate*dt,self.last_u+c.steer_rate*dt))
                mask,capped=self.actuator.actuate(u)
                throttle=self.throttle.command(speed,c.minimum_speed,restricted=True)
                mask=(mask&~1)|int(throttle['accelerating'])
                self.last_u=u
                return dict(perception=display,fresh=True,usable=True,mode='curve_creep',consecutive_lost=0,
                            filtered=None,confidence=creep['confidence'],e_lat=None,e_head=None,
                            target_offset=creep['target_offset'],error=creep['target_offset'],derivative=0.,
                            recovery=True,u=u,mask=mask,direction=self.actuator.direction,
                            pulse_accumulator=self.actuator.accumulator,steer_cap=capped,
                            pid=dict(reference=ref,creep_reference=creep,dt=dt,integral=0.,reset=True,
                                     p=requested,i=0.,d=0.,feedforward=0.,**throttle))
            self.lost+=1;self.reset()
            display.update(fresh=False,e_lat=None,e_head=None,target_offset=None,target_row=None)
            display.pop('control_target',None)
            # A=0: coast instead of accelerating blindly through missing evidence.
            return dict(perception=display,fresh=False,usable=False,mode='curve_lost_coast',consecutive_lost=self.lost,
                        filtered=None,confidence=0.,e_lat=None,e_head=None,target_offset=None,error=None,derivative=0.,
                        recovery=False,u=0.,mask=0,direction=0,pulse_accumulator=0.,steer_cap=False,
                        pid=dict(reference=ref,dt=dt,integral=0.,accelerating=False,throttle_duty=0.,
                                 throttle_reason='no_usable_road',minimum_speed_su_per_frame=c.minimum_speed,
                                 target_speed_su_per_frame=None,visual_speed_su_per_frame=speed,reset=True))
        reset |= (self.lost>0 or self.previous_near is None or
                  abs(ref['near'][1]-self.previous_near)>3000 or abs(ref['target'][1]-self.previous_far)>4500)
        self.lost=0
        error=ref['target_offset']+c.near_weight*ref['near_offset']+c.heading_weight*ref['heading']
        derivative=0. if reset or self.previous_error is None else (error-self.previous_error)/dt
        alpha=dt/(c.derivative_tau+dt)
        self.derivative=0. if reset else self.derivative+alpha*(derivative-self.derivative)
        if reset:self.integral=0.
        self.previous_error=error;self.previous_near=ref['near'][1];self.previous_far=ref['target'][1]
        confidence=ref['confidence']
        # Proportional response remains available when uncertain; damp noisy D and FF.
        quality=float(np.clip((confidence-c.min_confidence)/(.6-c.min_confidence),0.,1.))
        proportional=c.kp*error
        differential=c.kd*self.derivative*quality
        feedforward=float(np.clip(c.curvature_gain*ref['curvature']*ref['half_width'],-.35,.35))*quality
        integral_candidate=float(np.clip(self.integral+error*dt,-c.integral_limit,c.integral_limit))
        integral_output=c.ki*self.integral
        raw=proportional+integral_output+differential+feedforward
        limited=float(np.clip(raw,-1.,1.))
        u=float(np.clip(limited,self.last_u-c.steer_rate*dt,self.last_u+c.steer_rate*dt))
        rate_limited=abs(u-limited)>1e-9
        mask,capped=self.actuator.actuate(u)
        good=(confidence>=c.integral_confidence and ref['age_frames']==0 and abs(error)<.5)
        # Conditional integration also respects the downstream pulse turn cap.
        if good and not capped and not rate_limited and (abs(raw)<1 or error*raw<0):
            self.integral=integral_candidate
        # Explicit integral update is applied on the next decision, after checking
        # saturation, slew limiting and the actual downstream pulse cap.
        speed_limit=max(c.turn_speed_min,c.cruise_speed/(1+c.curvature_slowdown*abs(ref['curvature']*ref['half_width'])))
        uncertain=confidence<.4 or ref['age_frames']>8 or ref['sigma_su']>.25*ref['half_width']
        restricted=c.coast_on_uncertain and uncertain
        throttle=self.throttle.command(speed,c.minimum_speed if restricted else speed_limit,restricted=restricted)
        mask=(mask&~1)|int(throttle['accelerating'])
        self.last_u=u
        target_y=float(bev.ground_to_screen(*ref['target'])[1])
        display.update(rows=ref['rows'],e_lat=-ref['near_offset'],e_head=ref['heading'],
                       target_offset=ref['target_offset'],fresh=True,confidence=confidence,target_row=target_y)
        # Exact interpolated reference for dashboard; it need not be a grid sample.
        display['control_target']=dict(centre=float(bev.ground_to_screen(*ref['target'])[0]),y=target_y)
        return dict(perception=display,fresh=ref['age_frames']==0,usable=True,mode='curve_pid',consecutive_lost=0,
                    filtered=dict(e_lat=-ref['near_offset'],e_head=ref['heading'],target_offset=ref['target_offset']),
                    confidence=confidence,e_lat=-ref['near_offset'],e_head=ref['heading'],target_offset=ref['target_offset'],
                    error=error,derivative=self.derivative,recovery=False,u=u,mask=mask,
                    direction=self.actuator.direction,pulse_accumulator=self.actuator.accumulator,steer_cap=capped,
                    pid=dict(reference={k:v for k,v in ref.items() if k!='rows'},dt=dt,p=proportional,i=integral_output,
                             d=differential,feedforward=feedforward,raw=raw,integral=self.integral,reset=bool(reset),
                             rate_limited=rate_limited,speed_limit_su_per_frame=speed_limit,**throttle))
