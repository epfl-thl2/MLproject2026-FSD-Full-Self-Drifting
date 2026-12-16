"""Build a static course prior from an explicit RGB calibration recording."""
from pathlib import Path
import argparse,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
import numpy as np
from PIL import Image
from scipy import ndimage
from Project2.prediction.src.minimap import ROI,trace_loop,marker_candidates
from Project2.prediction.src.recording_archive import verify_archive,sha256


def build(recording,output):
    if output.exists():raise ValueError('Output already exists')
    checked=verify_archive(recording)
    if not checked['passed']:raise ValueError('Damaged calibration recording')
    files=sorted((recording/'frames').glob('frame_*.png'))
    x0,y0,x1,y1=ROI
    sample=np.stack([np.array(Image.open(p).convert('RGB'))[y0:y1,x0:x1] for p in files[::16]])
    white=(sample.min(-1)>230)&(sample.max(-1)-sample.min(-1)<12)
    mask=white.mean(0)>.65
    labels,_=ndimage.label(mask);sizes=np.bincount(labels.ravel());sizes[0]=0
    mask=ndimage.binary_closing(labels==np.argmax(sizes),structure=np.ones((3,3)))
    path=trace_loop(mask)
    markers=[]
    for p in files[::4]:
        candidates=marker_candidates(np.array(Image.open(p).convert('RGB')))
        if len(candidates)==1:markers.append(candidates[0]['position'])
    index=[int(np.argmin(np.linalg.norm(path-p,axis=1))) for p in markers]
    delta=(np.diff(index)+len(path)/2)%len(path)-len(path)/2
    if np.sum(delta)<0:path=path[::-1]
    start=int(np.argmin(np.linalg.norm(path-markers[0],axis=1)));path=np.roll(path,-start,axis=0)
    path=ndimage.gaussian_filter1d(path,1.,axis=0,mode='wrap')
    closed=np.vstack([path,path[0]])
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(closed,axis=0),axis=1))]
    dense_s=np.arange(0,s[-1],.25)
    dense=np.stack([np.interp(dense_s,s,closed[:,axis]) for axis in (0,1)],axis=-1)
    # Initial geometric scale from the established ground half-width and the
    # raster road width. This is explicit calibration, not a RAM-derived pose.
    width=ndimage.distance_transform_edt(mask)
    raster_half=float(np.median(width[np.rint(path[:,1]).astype(int),np.rint(path[:,0]).astype(int)]))
    scale=10800./raster_half
    asset=dict(version='peach_minimap_rgb_v1',roi=list(ROI),path=dense.tolist(),arc_length=dense_s.tolist(),
               length=float(s[-1]),su_per_pixel=scale,scale_method='10800 SU half-width / median minimap distance-transform radius; approximate',
               raster_half_width=raster_half,calibration_recording=str(recording.resolve()),
               calibration_integrity_sha256=sha256(recording/'integrity.json'),sampled_images=len(sample),
               direction_source='Signed marker displacement over RGB calibration recording; no commands or telemetry',
               scope='Known Peach Circuit Time Trial map; offline course calibration, runtime uses current/past RGB only')
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(asset,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in asset.items() if k not in ('path','arc_length')},indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--recording',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();build(a.recording,a.output)
