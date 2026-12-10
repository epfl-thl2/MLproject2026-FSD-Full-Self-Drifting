import copy,json,math,unittest
import numpy as np
from Project2.prediction.tests.test_minimap import asset,image,MOTION
from Project2.prediction.tests.test_curve_pid import perception
from Project2.prediction.src import bev
from Project2.prediction.src.minimap_local import LocalMinimapFollower,local_reference


def scene(offset=2000.,bend=0.):
    p=perception(offset=offset,bend=bend);p['tracking']['motion']=dict(MOTION)
    rows=[]
    for r in p['map_rows']:
        center=r['ground_lat']
        x,y=bev.ground_to_screen(center,r['ground_fwd']);right,_=bev.ground_to_screen(center+10800,r['ground_fwd'])
        rows.append(dict(y=float(y),centre=float(x),half_width=float(right-x),confidence=.9,visibility='both',left=float(2*x-right),right=float(right)))
    raw=dict(rows=rows,fresh=True,e_lat=-offset/10800,e_head=0.,target_offset=offset/10800,target_row=84,confidence=.9)
    return p,raw


class LocalMinimapTests(unittest.TestCase):
    def test_local_curve_steering_is_independent_of_wrong_map_heading(self):
        p,raw=scene();outputs=[]
        for heading in (math.pi/2,-math.pi/2):
            f=LocalMinimapFollower(asset());f.tracker.update(image(),100,MOTION);f.tracker.heading=heading
            d=f.control(image(),p,raw,104);outputs.append(d)
            self.assertEqual(d['mode'],'hybrid_curve');self.assertGreater(d['u'],0)
            self.assertEqual(d['minimap']['local_weight'],1.)
            json.dumps(d,allow_nan=False)
        self.assertEqual(outputs[0]['u'],outputs[1]['u'])

    def test_inconsistent_history_uses_current_rgb_instead(self):
        p,raw=scene();wrong,_=scene(offset=-18000.)
        p['map_rows']=wrong['map_rows']
        self.assertFalse(local_reference(p,raw)['valid'])
        d=LocalMinimapFollower(asset()).control(image(),p,raw,100)
        self.assertEqual(d['mode'],'hybrid_rgb');self.assertGreater(d['u'],0)

    def test_near_offset_is_not_overruled_by_a_far_point_across_the_image(self):
        p,raw=scene(offset=-6035.7142857,bend=8000./896000000.)
        d=LocalMinimapFollower(asset()).control(image(),p,raw,100)
        self.assertEqual(d['mode'],'hybrid_curve')
        self.assertGreater(d['e_lat'],.5) # Near road is to the left.
        self.assertGreater(d['target_offset'],0.) # Far bend points right.
        self.assertLess(d['u'],0.) # First correct near-road departure.

    def test_prediction_without_fresh_corroboration_does_not_become_local_control(self):
        p,raw=scene();raw['fresh']=False
        d=LocalMinimapFollower(asset()).control(image(),p,raw,100)
        self.assertEqual(d['mode'],'hybrid_map')
        self.assertEqual(d['pid']['target_speed_su_per_frame'],350.)

    def test_map_takeover_expires_even_if_marker_remains_visible(self):
        f=LocalMinimapFollower(asset());p,raw=scene();raw['fresh']=False
        for frame in range(100,344,4):d=f.control(image(),p,raw,frame)
        self.assertEqual(d['mode'],'hybrid_lost');self.assertEqual(d['mask'],0)
        self.assertFalse(d['usable'])
        raw['fresh']=True;d=f.control(image(),p,raw,344)
        self.assertEqual(d['mode'],'hybrid_curve');self.assertEqual(d['fusion']['fallback_frames'],0)

    def test_reference_and_control_do_not_modify_observations(self):
        p,raw=scene();old=copy.deepcopy((p,raw))
        LocalMinimapFollower(asset()).control(image(),p,raw,100)
        self.assertEqual((p,raw),old)


if __name__=='__main__':unittest.main()
