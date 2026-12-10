import copy
import unittest
import numpy as np
from PIL import Image
from Project2.prediction.src import bev, road_curve as rc, road_tracker as rt
from Project2.prediction.src.road_dashboard import overlay


MOTION=dict(valid=True,d_lat=0.,d_fwd=0.,d_yaw=0.)


def rows(f, x, age=0):
    result=[]
    for forward,lat in zip(f,x):
        px,y=bev.ground_to_screen(lat,forward)
        result.append(dict(ground_fwd=float(forward),ground_lat=float(lat),age_frames=age,
                           sigma_su=500.,confidence=.85,visibility='both',centre=float(px),y=float(y),
                           half_width=50.,ground_half_width=10800.))
    return result


class CurveTests(unittest.TestCase):
    def setUp(self):
        self.f=np.arange(6000.,48001.,1500.)
        self.x=1000.+.000008*(self.f-16000.)**2

    def test_preserves_real_bend_instead_of_flattening_it(self):
        result,_=rc.TemporalRoadCurve().update(rows(self.f,self.x),MOTION,10800.)
        np.testing.assert_allclose([r['ground_lat'] for r in result],self.x,atol=.01)

    def test_map_only_integration_preserves_control_during_detection_and_loss(self):
        from test_road_tracker import observation
        from Project2.prediction.src.road_follow import RoadFollower
        image=np.zeros((160,240,3),np.uint8)
        for priority in (True,False):
            baseline=rt.RoadTracker(rt.TrackerConfig(observation_priority=priority))
            smooth=rt.RoadTracker(rt.TrackerConfig(observation_priority=priority,curve_smoothing=True))
            a,b=RoadFollower(),RoadFollower()
            for i in range(20):
                raw=observation(centre=1500.+400*np.sin(i),sides=() if 8<=i<=13 else ('left','right'))
                motion=dict(MOTION,d_fwd=600.,d_yaw=.02)
                pa=baseline.update(image,100+i*4,raw,motion)
                pb=smooth.update(image,100+i*4,raw,motion)
                for key in ('e_lat','e_head','target_offset','fresh','target_id','rows'):
                    self.assertEqual(pa.get(key),pb.get(key))
                da,db=a.control(pa,{}),b.control(pb,{})
                self.assertEqual(da['u'],db['u'])
                self.assertEqual(da['mask'],db['mask'])
                self.assertIn('map_rows',pb)

    def test_control_opt_in_uses_the_smoothed_target(self):
        from test_road_tracker import observation
        tracker=rt.RoadTracker(rt.TrackerConfig(curve_smoothing=True,curve_control=True))
        result=tracker.fuse(observation(centre=1500.),MOTION)
        self.assertTrue(result['fresh'])
        self.assertTrue(result['tracking']['curve']['control_enabled'])
        self.assertIs(result['rows'],result['map_rows'])
        target=next(r for r in result['rows'] if r['y']==result['target_row'])
        self.assertAlmostEqual(result['target_offset'],target['ground_lat']/target['ground_half_width'])

    def test_reduces_outlier_and_jitter_against_known_curved_truth(self):
        curve=rc.TemporalRoadCurve()
        curve.update(rows(self.f,self.x),MOTION,10800.)
        noisy=self.x+np.where(np.arange(len(self.x))%2,800.,-800.)
        noisy[14]+=7000.
        result,info=curve.update(rows(self.f,noisy),MOTION,10800.)
        smooth=np.array([r['ground_lat'] for r in result])
        self.assertLess(np.sqrt(np.mean((smooth-self.x)**2)),np.sqrt(np.mean((noisy-self.x)**2))*.4)
        self.assertLess(abs(smooth[14]-self.x[14]),2000.)
        self.assertGreater(info['temporal_points'],10)

    def test_large_turn_is_aligned_before_temporal_smoothing(self):
        curve=rc.TemporalRoadCurve()
        curve.update(rows(self.f,self.x),MOTION,10800.)
        motion=dict(MOTION,d_lat=700.,d_fwd=4000.,d_yaw=.14)
        x,f=bev.warp_points(self.x,self.f,700.,4000.,.14)
        result,info=curve.update(rows(f,x),motion,10800.)
        fit=np.array([r['ground_lat'] for r in result])
        # Correctly aligned history should not drag the bend back into the old frame.
        self.assertLess(np.max(np.abs(fit-x)),120.)
        self.assertGreater(info['temporal_points'],10)

    def test_coherent_new_corridor_releases_wrong_motion_prior(self):
        curve=rc.TemporalRoadCurve()
        curve.update(rows(self.f,self.x),MOTION,10800.)
        result,info=curve.update(rows(self.f,self.x+2500),MOTION,10800.)
        self.assertTrue(info['coherent_release'])
        np.testing.assert_allclose([r['ground_lat'] for r in result],self.x+2500,atol=.01)

    def test_reset_empty_and_age_cannot_create_or_prolong_evidence(self):
        curve=rc.TemporalRoadCurve()
        initial=rows(self.f,self.x)
        original=copy.deepcopy(initial)
        curve.update(initial,MOTION,10800.)
        self.assertEqual(initial,original)
        stale=rows(self.f,self.x,age=24)
        out,_=curve.update(stale,MOTION,10800.)
        self.assertEqual([r['age_frames'] for r in out],[24]*len(out))
        out,info=curve.update(rows(self.f,self.x),MOTION,10800.)
        self.assertEqual(info['temporal_points'],0)
        out,_=curve.update([],MOTION,10800.)
        self.assertEqual(out,[])
        self.assertEqual(curve.previous,[])
        curve.update(initial,MOTION,10800.)
        _,info=curve.update(initial,dict(MOTION,valid=False),10800.)
        self.assertEqual(info['temporal_points'],0)

    def test_does_not_bridge_unsupported_depths_or_folded_road(self):
        curve=rc.TemporalRoadCurve()
        source=rows(self.f[:7],self.x[:7])+rows(self.f[-7:],self.x[-7:])
        out,info=curve.update(source,MOTION,10800.)
        self.assertEqual(len(out),14)
        self.assertEqual(info['segments'],2)
        fit=rc.supported_interpolation([0,2,4,2,3],[0,1,2,10,11],np.array([1.,2.5,5.]),5.)
        self.assertAlmostEqual(fit[0],.5)
        self.assertTrue(np.isnan(fit[1]) and np.isnan(fit[2]))

    def test_overlay_does_not_change_curve_and_normal_ribbon_has_fixed_width(self):
        out,_=rc.TemporalRoadCurve().update(rows(self.f,self.x),MOTION,10800.)
        for r in out:
            self.assertAlmostEqual(np.linalg.norm(np.array(r['curve_right'])-r['curve_left']),21600.)
        p=dict(rows=out,tracking=dict(curve=dict(enabled=True)))
        original=copy.deepcopy(p)
        self.assertEqual(overlay(Image.new('RGB',(240,160)),dict(perception=p)).size,(720,480))
        self.assertEqual(p,original)


if __name__=='__main__':unittest.main()
