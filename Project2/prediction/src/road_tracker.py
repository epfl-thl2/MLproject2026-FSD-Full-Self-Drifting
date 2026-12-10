"""Causal, kart-relative local road tracking. Images only; no game RAM/action inputs.

Observed boundary polylines are warped by visual ego-motion before fusion.
History has finite age and uncertainty; a screen-edge occlusion never becomes
a measured road edge. The legacy colour detector remains unchanged.
"""
from dataclasses import dataclass,asdict
import math
import time
import numpy as np
from scipy import optimize
from . import bev,road_edges
from .visual_odometry import MotionEstimator,ground_mask
from .road_curve import TemporalRoadCurve


@dataclass(frozen=True)
class TrackerConfig:
    max_age_frames:int=24
    grid_step:float=1500.
    initial_half_width:float=10800.
    innovation_gate:float=3500.
    motion_cost_limit:float=18.
    adaptive_lookahead:bool=False
    lookahead_seconds:float=.8
    current_correction_limit:float=.25
    fast_motion:bool=False
    observation_priority:bool=False
    curve_smoothing:bool=False
    curve_control:bool=False
    curve_strength:float=8.
    curve_temporal_weight:float=.6

    def __post_init__(self):
        if not 4<=self.max_age_frames<=60 or not 500<=self.grid_step<=3000:
            raise ValueError('Invalid road memory/grid')
        if not 4000<=self.initial_half_width<=18000 or not 1000<=self.innovation_gate<=10000:
            raise ValueError('Invalid road width/gate')
        if not 0<self.motion_cost_limit<=50 or not .2<=self.lookahead_seconds<=1.2:
            raise ValueError('Invalid motion/lookahead limit')
        if not 0<=self.current_correction_limit<=1:raise ValueError('Invalid current-observation correction bound')
        if not 0<=self.curve_strength<=100 or not 0<=self.curve_temporal_weight<=4:
            raise ValueError('Invalid curve regularization strength')
        if self.curve_control and not self.curve_smoothing:
            raise ValueError('Curve control requires curve smoothing')


def interpolate(f,x,q,max_gap=14000.):
    """Interpolate supported segments only; never extrapolate unseen road."""
    f=np.asarray(f);x=np.asarray(x);q=np.asarray(q)
    valid=np.isfinite(f)&np.isfinite(x)
    f,x=f[valid],x[valid]
    if len(f)<2: return np.full(q.shape,np.nan)
    order=np.argsort(f);f,x=f[order],x[order]
    unique=np.r_[True,np.diff(f)>1e-3];f,x=f[unique],x[unique]
    if len(f)<2:return np.full(q.shape,np.nan)
    out=np.interp(q,f,x,left=np.nan,right=np.nan)
    upper=np.clip(np.searchsorted(f,q),1,len(f)-1)
    out[(f[upper]-f[upper-1])>max_gap]=np.nan
    return out


class VisualMotion:
    def __init__(self,cost_limit=18.,fast=False):
        self.estimator=MotionEstimator(stride=4)
        self.mask=ground_mask();self.prior=None;self.cost_limit=cost_limit
        self.fast=fast

    def local_estimate(self,a,b,gap):
        a,b=self.estimator.prepare(a),self.estimator.prepare(b)
        scale=np.array([200.,200.,.01])
        initial=np.array([self.prior[k] for k in ('d_lat','d_fwd','d_yaw')])/scale
        simplex=np.vstack([initial,initial+[.6,0,0],initial+[0,.6,0],initial+[0,0,.8]])
        best=None
        for dy in (0.,-1.,1.):
            if dy and best[0]<8:break
            fit=optimize.minimize(lambda x:self.estimator.cost(x*scale,a,b,dy),initial,method='Nelder-Mead',
                options=dict(initial_simplex=simplex,maxiter=70,xatol=.03,fatol=.03))
            if best is None or fit.fun<best[0]:best=(float(fit.fun),fit.x*scale,dy)
        cost,motion,dy=best
        return dict(d_lat=float(motion[0]),d_fwd=float(motion[1]),d_yaw=float(motion[2]),dy=dy,
                    cost=cost,cost_static=self.estimator.cost((0,0,0),a,b),mode='local')

    def estimate(self,a,b,gap):
        start=time.perf_counter()
        difference=float(np.abs(a.astype(float)-b.astype(float))[self.mask].mean())
        if difference<.15:
            return dict(valid=True,d_lat=0.,d_fwd=0.,d_yaw=0.,dy=0.,cost=0.,mode='unchanged',elapsed_ms=(time.perf_counter()-start)*1000)
        result=self.local_estimate(a,b,gap) if self.fast and self.prior is not None else None
        if result is None or result['cost']>self.cost_limit:
            result=self.estimator.estimate(a,b,gap,prior=self.prior,retrack_cost=self.cost_limit)
        valid=(result['cost']<self.cost_limit and result['cost']<=result['cost_static']*1.1+1
               and abs(result['d_lat'])<600*gap and -200*gap<result['d_fwd']<1300*gap
               and abs(result['d_yaw'])<math.radians(3.5*gap))
        self.prior=result if valid else None
        return dict(result,valid=bool(valid),elapsed_ms=(time.perf_counter()-start)*1000)


class RoadTracker:
    def __init__(self,config=None,half_widths=None,lookahead_row=84):
        self.config=config or TrackerConfig()
        self.half_widths=half_widths or {};self.lookahead_row=lookahead_row
        self.grid=np.arange(0,60001,self.config.grid_step)
        self.motion=VisualMotion(self.config.motion_cost_limit,self.config.fast_motion)
        self.previous_rgb=None;self.previous_frame=None
        self.sides={};self.width=self.config.initial_half_width;self.speed=None
        self.conflict_frames=0;self.previous_target_f=None;self.last_control_target=None
        self.curve=TemporalRoadCurve(self.config.grid_step,self.config.curve_strength,
                                     self.config.curve_temporal_weight,self.config.max_age_frames)

    def reset(self):
        self.sides={};self.speed=None;self.conflict_frames=0;self.previous_target_f=None;self.last_control_target=None
        self.motion.prior=None
        self.curve.reset()

    def update(self,rgb,frame,observation=None,motion=None):
        started=time.perf_counter()
        gap=frame-self.previous_frame if self.previous_frame is not None else 0
        raw=observation if observation is not None else road_edges.control_observation(rgb,self.half_widths,lookahead_row=self.lookahead_row)
        if gap!=4:
            self.reset();motion=dict(valid=False,mode='reset',d_lat=0.,d_fwd=0.,d_yaw=0.,cost=None)
        elif motion is None:
            motion=self.motion.estimate(self.previous_rgb,np.asarray(rgb),gap)
        self.previous_rgb=np.asarray(rgb).copy();self.previous_frame=frame
        result=self.fuse(raw,motion,gap or 4)
        result['visual_offroad_fraction']=float(road_edges.grass_mask(rgb)[151:157,108:132].mean())
        result['visual_offroad']=result['visual_offroad_fraction']>.65
        if self.config.observation_priority and raw.get('fresh'):
            # Conservative deployment: the map runs continuously, but it only
            # replaces the control target when current observations disappear.
            saved_tracking=dict(result['tracking']);map_rows=result.get('map_rows',result['rows'])
            result=self.current_fallback(raw,result)
            result['tracking']=dict(saved_tracking,mode='current_priority')
            result['map_rows']=map_rows
        result['tracking']['elapsed_ms']=(time.perf_counter()-started)*1000
        return result

    def fuse(self,raw,motion,gap=4):
        c=self.config;predicted={}
        if motion.get('valid'):
            if self.last_control_target is not None:
                x,f=bev.warp_points(*self.last_control_target,motion['d_lat'],motion['d_fwd'],motion['d_yaw'])
                self.last_control_target=(float(x),float(f)) if f>2000 else None
            speed=max(0.,motion['d_fwd']/gap)
            self.speed=speed if self.speed is None else .25*speed+.75*self.speed
            for side,old in self.sides.items():
                lat,fwd=bev.warp_points(old['lat'],old['fwd'],motion['d_lat'],motion['d_fwd'],motion['d_yaw'])
                sigma=np.sqrt(old['sigma']**2+(180+.04*abs(motion['d_fwd'])+.006*np.abs(fwd))**2)
                age=old['age']+gap
                keep=(age<=c.max_age_frames)&(fwd>-5000)&(fwd<70000)
                predicted[side]=dict(lat=interpolate(fwd[keep],lat[keep],self.grid),
                    sigma=interpolate(fwd[keep],sigma[keep],self.grid),age=interpolate(fwd[keep],age[keep],self.grid))
        else:
            self.sides={};self.speed=None;self.last_control_target=None
        if raw.get('fresh'):
            target=next((r for r in raw['rows'] if r['y']==raw.get('target_row')),None)
            if target:
                x,f=bev.screen_to_ground(target['centre'],target['y'])
                self.last_control_target=(float(x),float(f))

        observed={};both=[]
        for side in ('left','right'):
            points=[r for r in raw.get('rows',[]) if side in r]
            if points:
                x=np.asarray([r[side] for r in points]);y=np.asarray([r['y'] for r in points])
                lat,fwd=bev.screen_to_ground(x,y)
                observed[side]=interpolate(fwd,lat,self.grid)
        for r in raw.get('rows',[]):
            if 'left' in r and 'right' in r:
                left,fwd=bev.screen_to_ground(r['left'],r['y']);right,_=bev.screen_to_ground(r['right'],r['y'])
                both.append((float(fwd),float((left+right)/2),float((right-left)/2)))
        if len(both)>=3:
            b=np.asarray(sorted(both));slope=np.gradient(b[:,1],b[:,0])
            normal=b[:,2]/np.sqrt(1+slope*slope)
            good=normal[(normal>6000)&(normal<16000)]
            if len(good):self.width=.95*self.width+.05*float(np.median(good))

        rejected=accepted=0;self.sides={}
        for side in ('left','right'):
            obs=observed.get(side,np.full(self.grid.shape,np.nan))
            pred=predicted.get(side,{k:np.full(self.grid.shape,np.nan) for k in ('lat','sigma','age')})
            valid=np.isfinite(pred['lat'])&np.isfinite(pred['sigma'])
            seen=np.isfinite(obs)
            innovation=np.abs(obs-pred['lat'])
            reject=seen&valid&(innovation>c.innovation_gate+2*pred['sigma'])
            rejected+=int(reject.sum());accepted+=int((seen&~reject).sum())
            use=seen&~reject
            lat=pred['lat'].copy();sigma=pred['sigma'].copy();age=pred['age'].copy()
            _,ys=bev.ground_to_screen(np.zeros_like(self.grid),self.grid)
            px_scale,_=bev.screen_to_ground(np.full_like(self.grid,121),ys)
            obs_sigma=np.maximum(300.,px_scale*3.)
            gain=np.where(valid,pred['sigma']**2/(pred['sigma']**2+obs_sigma**2),1.)
            lat[use&valid]+=gain[use&valid]*(obs[use&valid]-lat[use&valid])
            lat[use&~valid]=obs[use&~valid]
            sigma[use&valid]=np.sqrt((1-gain[use&valid])*pred['sigma'][use&valid]**2)
            sigma[use&~valid]=obs_sigma[use&~valid]
            age[use]=0
            keep=np.isfinite(lat)&np.isfinite(age)&(age<=c.max_age_frames)
            self.sides[side]=dict(lat=lat[keep],fwd=self.grid[keep],sigma=sigma[keep],age=age[keep])

        # A coherent two-sided new road must be allowed to replace a bad prior.
        if rejected>accepted and len(both)>=3:self.conflict_frames+=gap
        else:self.conflict_frames=0
        reinitialized=False
        if self.conflict_frames>=8:
            self.sides={};self.conflict_frames=0;reinitialized=True
            for side,lat in observed.items():
                keep=np.isfinite(lat)
                self.sides[side]=dict(lat=lat[keep],fwd=self.grid[keep],sigma=np.full(int(keep.sum()),700.),age=np.zeros(int(keep.sum())))

        centers={};edges={}
        for side,curve in self.sides.items():
            if len(curve['lat'])<2:continue
            f,x=curve['fwd'],curve['lat'];slope=np.gradient(x,f)
            sign=1 if side=='left' else -1
            norm=np.sqrt(1+slope*slope)
            cx=x+sign*self.width/norm;cf=f-sign*self.width*slope/norm
            centers[side]=dict(lat=interpolate(cf,cx,self.grid),age=interpolate(cf,curve['age'],self.grid),
                               sigma=interpolate(cf,curve['sigma'],self.grid),slope=interpolate(cf,slope,self.grid))
            edges[side]={k:interpolate(f,curve[k],self.grid) for k in ('lat','age','sigma')}
        rows=[]
        for i,f in enumerate(self.grid):
            available=[s for s in ('left','right') if s in edges and np.isfinite(edges[s]['lat'][i])]
            if len(available)==2:
                left,right=edges['left']['lat'][i],edges['right']['lat'][i]
                half=(right-left)/2
                if not .4*self.width<half<3*self.width:continue
                centre=(left+right)/2;age=max(edges[s]['age'][i] for s in available)
                sigma=max(edges[s]['sigma'][i] for s in available);visibility='both' if age==0 else 'history'
                base_conf=1.
            else:
                options=[s for s in centers if np.isfinite(centers[s]['lat'][i])]
                if not options:continue
                side=min(options,key=lambda s:centers[s]['sigma'][i]+200*centers[s]['age'][i])
                center=centers[side];centre=center['lat'][i];age=center['age'][i];sigma=center['sigma'][i]
                half=self.width*np.sqrt(1+center['slope'][i]**2);visibility=side if age==0 else 'history';base_conf=.55
            confidence=base_conf*max(0.,1-age/(c.max_age_frames+4))*math.exp(-sigma/self.width)
            x,y=bev.ground_to_screen(centre,f);xr,_=bev.ground_to_screen(centre+half,f)
            if not np.isfinite(x) or not 72<=y<=148 or confidence<.12:continue
            row=dict(y=float(y),centre=float(x),half_width=float(xr-x),confidence=float(confidence),visibility=visibility,
                     ground_lat=float(centre),ground_fwd=float(f),ground_half_width=float(half),age_frames=float(age),sigma_su=float(sigma))
            # Only actual current measurements get visible edge markers.
            for side in available:
                row['ground_'+side]=[float(edges[side]['lat'][i]),float(f)]
                row[side+'_age_frames']=float(edges[side]['age'][i])
                if edges[side]['age'][i]==0:
                    xx,_=bev.ground_to_screen(edges[side]['lat'][i],f);row[side]=float(xx)
            rows.append(row)
        curve_info=dict(enabled=False)
        map_rows=None
        if c.curve_smoothing:
            map_rows,curve_info=self.curve.update(rows,motion,self.width,gap,reinitialized)
            curve_info['control_enabled']=c.curve_control
            if c.curve_control:rows=map_rows
        distance=float(bev.screen_to_ground(120,self.lookahead_row)[1])
        if c.adaptive_lookahead and self.speed is not None:
            distance=float(np.clip(self.speed*59.7275*c.lookahead_seconds,30000,50000))
        following_last_target=not raw.get('fresh') and self.last_control_target is not None
        if following_last_target:distance=float(np.clip(self.last_control_target[1],5000,55000))
        result=dict(points=raw.get('points',[]),rows=rows,e_lat=None,e_head=None,target_offset=None,
                    recovery_direction=raw.get('recovery_direction'),confidence=0.,fresh=False,
                    target_id='tracked_ground',tracking=dict(config=asdict(c),motion=motion,accepted=accepted,rejected=rejected,
                    curve=curve_info,
                    reinitialized=reinitialized,normal_half_width_su=self.width,speed_su_per_frame=self.speed,
                    requested_lookahead_su=distance,mode='unavailable'))
        if map_rows is not None:result['map_rows']=map_rows
        candidates=[r for r in rows if (5000 if following_last_target else 20000)<=r['ground_fwd']<=55000 and r['confidence']>=.16]
        if not candidates:return self.current_fallback(raw,result)
        target=min(candidates,key=lambda r:abs(r['ground_fwd']-distance))
        if abs(target['ground_fwd']-distance)>18000:return self.current_fallback(raw,result)
        limited=0
        # Compare at the same ground depth, not unrelated image scanlines.
        # A fresh visible corridor constrains how much its history may move it.
        if raw.get('fresh'):
            raw_f=[];raw_x=[];raw_half=[]
            for r in raw['rows']:
                x,f=bev.screen_to_ground(r['centre'],r['y'])
                right,_=bev.screen_to_ground(r['centre']+r['half_width'],r['y'])
                raw_f.append(f);raw_x.append(x);raw_half.append(right-x)
            f=np.array([r['ground_fwd'] for r in rows])
            refs=interpolate(raw_f,raw_x,f);halves=interpolate(raw_f,raw_half,f)
            for r,ref,half in zip(rows,refs,halves):
                if c.curve_control or not np.isfinite(ref) or half<=0 or r['age_frames']>0:continue
                corrected=float(np.clip(r['ground_lat'],ref-c.current_correction_limit*half,ref+c.current_correction_limit*half))
                limited+=int(abs(corrected-r['ground_lat'])>1e-3)
                r['ground_lat']=corrected;r['centre']=float(bev.ground_to_screen(corrected,r['ground_fwd'])[0])
            raw_target_f=float(bev.screen_to_ground(120,raw['target_row'])[1])
            if abs(target['ground_fwd']-raw_target_f)>6000:return self.current_fallback(raw,result)
        near=min(rows,key=lambda r:abs(r['ground_fwd']-17000))
        heading=math.atan2(target['ground_lat']-near['ground_lat'],target['ground_fwd']-near['ground_fwd']) if target['ground_fwd']>near['ground_fwd'] else 0.
        result.update(e_lat=-near['ground_lat']/near['ground_half_width'],e_head=heading,
                      target_offset=target['ground_lat']/target['ground_half_width'],target_row=target['y'],
                      confidence=target['confidence'],fresh=True)
        result['reset_derivative']=self.previous_target_f is not None and abs(self.previous_target_f-target['ground_fwd'])>3000
        self.previous_target_f=target['ground_fwd']
        result['tracking'].update(mode='predicted' if target['age_frames']>0 else 'observed',
                                  target_age_frames=target['age_frames'],target_sigma_su=target['sigma_su'],
                                  target_ground=[target['ground_lat'],target['ground_fwd']],limited_rows=limited,
                                  following_last_visible_target=following_last_target)
        return result

    def current_fallback(self,raw,result):
        """Sparse fresh observations stay usable; never label them temporal estimates."""
        if not raw.get('fresh'):return result
        rows=[]
        for r in raw['rows']:
            x,f=bev.screen_to_ground(r['centre'],r['y'])
            right,_=bev.screen_to_ground(r['centre']+r['half_width'],r['y'])
            rows.append(dict(r,ground_lat=float(x),ground_fwd=float(f),ground_half_width=float(right-x),
                             age_frames=0.,sigma_su=1500.))
        result.update({k:raw[k] for k in ('e_lat','e_head','target_offset','target_row','recovery_direction','confidence','fresh')})
        result.update(rows=rows,target_id='raw_fallback_'+str(raw['target_row']))
        result['tracking'].update(mode='raw_fallback',target_age_frames=0.,target_sigma_su=1500.)
        return result
