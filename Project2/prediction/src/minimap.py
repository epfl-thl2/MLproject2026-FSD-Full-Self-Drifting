"""Image-only Peach Circuit minimap geometry, marker matching and local preview.

The small HUD map is a course prior, not ground truth vehicle telemetry. This
prototype is for Mario Time Trial (one blinking pink/white player marker).
"""
from collections import deque
import json
import math
from pathlib import Path
import numpy as np
from scipy import ndimage

ROI=(178,96,232,158)


def wrap(angle):return (angle+math.pi)%(2*math.pi)-math.pi


def marker_candidates(rgb,roi=ROI):
    x0,y0,x1,y1=roi
    a=np.asarray(rgb)[y0:y1,x0:x1,:3].astype(np.int16)
    black=a.max(axis=2)<25
    pink=(a[:,:,0]>220)&(a[:,:,0]-np.maximum(a[:,:,1],a[:,:,2])>100)
    white=(a.min(axis=2)>230)&(a.max(axis=2)-a.min(axis=2)<12)
    # The 2x2 centre blinks pink/white; its eight black border pixels persist.
    output=[]
    for y,x in np.argwhere(pink|white):
        if not (1<=x<a.shape[1]-2 and 1<=y<a.shape[0]-2):continue
        center_pink=bool(pink[y:y+2,x:x+2].all())
        if not center_pink and not white[y:y+2,x:x+2].all():continue
        count=int(black[y-1,x:x+2].sum()+black[y+2,x:x+2].sum()+
                  black[y:y+2,x-1].sum()+black[y:y+2,x+2].sum())
        if count>=7:
            output.append(dict(position=[float(x+.5),float(y+.5)],color='pink' if center_pink else 'white',
                               confidence=1. if center_pink else .85))
    return output


def skeletonize(mask):
    """Two-subiteration thinning; preserve a closed, one-pixel-wide road loop."""
    a=np.pad(np.asarray(mask,dtype=np.uint8),1)
    for _ in range(100):
        changed=False
        for sub in range(2):
            p=[a[:-2,1:-1],a[:-2,2:],a[1:-1,2:],a[2:,2:],a[2:,1:-1],a[2:,:-2],a[1:-1,:-2],a[:-2,:-2]]
            count=sum(p);trans=sum((p[k]==0)&(p[(k+1)%8]==1) for k in range(8))
            clear=(a[1:-1,1:-1]>0)&(count>=2)&(count<=6)&(trans==1)
            if sub==0:clear&=(p[0]*p[2]*p[4]==0)&(p[2]*p[4]*p[6]==0)
            else:clear&=(p[0]*p[2]*p[6]==0)&(p[0]*p[4]*p[6]==0)
            if clear.any():changed=True;a[1:-1,1:-1][clear]=0
        if not changed:break
    return a[1:-1,1:-1].astype(bool)


def trace_loop(mask):
    points=set(map(tuple,np.argwhere(skeletonize(mask))))
    def neighbours(p):
        y,x=p;result=[]
        for dy in (-1,0,1):
            for dx in (-1,0,1):
                q=y+dy,x+dx
                if q==p or q not in points:continue
                if dx and dy and ((y+dy,x) in points or (y,x+dx) in points):continue
                result.append(q)
        return sorted(result)
    if not points or any(len(neighbours(p))!=2 for p in points):
        raise ValueError('Minimap skeleton is not an unambiguous closed loop')
    start=min(points);previous=None;current=start;path=[]
    while current!=start or not path:
        if current in path:raise ValueError('Unexpected minimap branch')
        path.append(current)
        nxt=next(p for p in neighbours(current) if p!=previous)
        previous,current=current,nxt
    if len(path)!=len(points):raise ValueError('Disconnected minimap loops')
    return np.array([(x,y) for y,x in path],dtype=float)


class CourseMap:
    def __init__(self,asset):
        self.asset=json.loads(Path(asset).read_text(encoding='utf-8')) if isinstance(asset,(str,Path)) else asset
        self.roi=tuple(self.asset['roi']);self.path=np.asarray(self.asset['path'],dtype=float)
        self.s=np.asarray(self.asset['arc_length'],dtype=float)
        self.length=float(self.asset['length']);self.scale=float(self.asset['su_per_pixel'])
        self.x=np.r_[self.path[:,0],self.path[0,0]];self.y=np.r_[self.path[:,1],self.path[0,1]]
        self.extended_s=np.r_[self.s,self.length]

    def point(self,s):
        q=np.asarray(s)%self.length
        return np.stack((np.interp(q,self.extended_s,self.x),np.interp(q,self.extended_s,self.y)),axis=-1)

    def tangent(self,s,span=1.5):
        delta=self.point(s+span)-self.point(s-span)
        return float(math.atan2(delta[1],delta[0]))

    def match(self,position,prior=None,max_advance=12.):
        distance=np.linalg.norm(self.path-np.asarray(position),axis=1)
        allowed=np.ones(len(distance),dtype=bool)
        if prior is not None:
            ds=(self.s-prior+self.length/2)%self.length-self.length/2
            allowed=(ds>=-3)&(ds<=max_advance)
        if not allowed.any():return None
        cost=np.where(allowed,distance,np.inf)
        i=int(np.argmin(cost))
        return dict(s=float(self.s[i]),distance=float(distance[i]),index=i)


class MinimapTracker:
    def __init__(self,course):
        self.course=course;self.reset()

    def reset(self):
        self.position=None;self.s=None;self.heading=None;self.frame=None;self.last_seen=None
        self.history=deque(maxlen=40);self.speed=None;self.last_heading_measurement=None
        self.yaw_integral=0.

    def update(self,rgb,frame,motion=None):
        c=self.course;gap=frame-self.frame if self.frame is not None else 4
        if gap!=4:self.reset()
        self.frame=frame
        motion=motion or {}
        if motion.get('valid'):self.yaw_integral+=motion['d_yaw']
        if self.heading is not None and motion.get('valid'):
            self.heading=wrap(self.heading+motion['d_yaw'])
        candidates=[]
        for candidate in marker_candidates(rgb,c.roi):
            match=c.match(candidate['position'],self.s)
            if match is None or match['distance']>9:continue
            displacement=np.linalg.norm(np.asarray(candidate['position'])-self.position) if self.position is not None else 0.
            age=frame-self.last_seen if self.last_seen is not None else 4
            if self.position is not None and displacement>max(3.,age*.32):continue
            candidates.append((match['distance']+.3*displacement,candidate,match))
        observed=bool(candidates)
        if observed:
            candidates.sort(key=lambda x:x[0]);_,candidate,match=candidates[0]
            position=np.asarray(candidate['position'])
            if len(candidates)>1 and candidates[1][0]-candidates[0][0]<.5:
                observed=False
            else:
                if self.heading is None:self.heading=c.tangent(match['s'])
                moved=not self.history or np.linalg.norm(position-self.history[-1][1])>0
                # A several-pixel baseline reduces subpixel HUD quantization noise.
                baseline=None
                for old_frame,old_position,old_yaw in reversed(self.history):
                    distance=float(np.linalg.norm(position-old_position))
                    if frame-old_frame>=12 and distance>=3.:
                        baseline=old_frame,old_position,distance,old_yaw;break
                if baseline:
                    old_frame,old_position,distance,old_yaw=baseline
                    displacement=position-old_position
                    measured=math.atan2(displacement[1],displacement[0])
                    measured=wrap(measured+.5*(self.yaw_integral-old_yaw))
                    # An unchanged quantized marker is not a new heading measurement.
                    # Reapplying its old travel direction would suppress genuine yaw
                    # when the kart turns slowly or is moving across grass.
                    if moved:
                        yaw_error=wrap(measured-self.heading)
                        base_gain=.16 if motion.get('valid') else .45
                        elapsed=frame-self.last_heading_measurement if self.last_heading_measurement is not None else 4
                        gain=min(.65,1-(1-base_gain)**min(3.,max(1.,elapsed/4)))
                        self.heading=wrap(self.heading+gain*yaw_error)
                        self.last_heading_measurement=frame
                    speed=distance*c.scale/(frame-old_frame)
                    self.speed=speed if self.speed is None else .25*speed+.75*self.speed
                if moved:
                    self.history.append((frame,position.copy(),self.yaw_integral))
                self.position=position;self.s=match['s'];self.last_seen=frame
        age=frame-self.last_seen if self.last_seen is not None else None
        if age is None or age>12 or self.heading is None:
            return dict(valid=False,reason='marker_missing',marker_age_frames=age,candidates=len(candidates))
        position=self.position.copy()
        if not observed and motion.get('valid'):
            # Predict this interval only; accumulated fallback lasts at most 12 frames.
            forward=np.array([math.cos(self.heading),math.sin(self.heading)])
            right=np.array([-forward[1],forward[0]])
            position+=(forward*motion['d_fwd']+right*motion['d_lat'])/c.scale
            self.position=position
        center=c.point(self.s);tangent=c.tangent(self.s)
        cross=float(np.dot(position-center,[-math.sin(tangent),math.cos(tangent)]))
        preview=[]
        for delta in np.arange(0.,18.1,1.):
            p=c.point(self.s+delta);d=(p-position)*c.scale
            forward=np.array([math.cos(self.heading),math.sin(self.heading)])
            right=np.array([-forward[1],forward[0]])
            preview.append(dict(map=p.tolist(),lat=float(d@right),fwd=float(d@forward),ahead_pixels=float(delta)))
        turn=wrap(c.tangent(self.s+9)-tangent)
        return dict(valid=True,reason='observed' if observed else 'short_prediction',position=position.tolist(),
                    s=self.s,progress=self.s/c.length,heading=self.heading,road_heading=tangent,
                    heading_error=wrap(tangent-self.heading),cross_track_pixels=cross,marker_age_frames=age,
                    speed_su_per_frame=self.speed,preview=preview,preview_turn=turn,
                    confidence=float((1. if observed else .5)*max(.2,1-age/16)),
                    map_length=c.length,su_per_pixel=c.scale)
