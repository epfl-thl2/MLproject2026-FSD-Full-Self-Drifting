import unittest
import numpy as np
from Project2.prediction.src import bev,road_tracker as rt


def observation(centre=0.,half=10800.,sides=('left','right')):
    rows=[]
    for y in range(84,145,4):
        f=float(bev.screen_to_ground(120,y)[1]);x=float(bev.ground_to_screen(centre,f)[0])
        row=dict(y=y,centre=x,half_width=50.,visibility='both')
        for side,direction in [('left',-1),('right',1)]:
            px=float(bev.ground_to_screen(centre+direction*half,f)[0])
            if side in sides and 0<px<239:row[side]=px
        if 'left' in row or 'right' in row:rows.append(row)
    return dict(rows=rows,points=[],recovery_direction=None,fresh=bool(rows),target_row=84,
                target_offset=centre/half,e_lat=-centre/half,e_head=0.,confidence=1.)


MOTION=dict(valid=True,d_lat=0.,d_fwd=0.,d_yaw=0.,cost=0.,mode='synthetic')


class TrackerTests(unittest.TestCase):
    def test_ground_overlay_does_not_clip_or_mutate_offscreen_estimates(self):
        import copy
        from PIL import Image
        from Project2.prediction.src.road_dashboard import overlay
        t=rt.RoadTracker();t.fuse(observation(),MOTION)
        p=t.fuse(observation(sides=()),dict(MOTION,d_lat=20000.))
        original=copy.deepcopy(p)
        im=overlay(Image.new('RGB',(240,160)),dict(perception=p))
        self.assertEqual(im.size,(720,480))
        self.assertEqual(p,original)

    def test_lost_near_target_is_advected_instead_of_requiring_far_road(self):
        t=rt.RoadTracker()
        raw=observation()
        raw['rows']=[r for r in raw['rows'] if r['y']>=100]
        raw['target_row']=100
        t.fuse(raw,MOTION)
        original=t.last_control_target[1]
        result=t.fuse(observation(sides=()),dict(MOTION,d_fwd=2000))
        self.assertTrue(result['fresh'])
        self.assertTrue(result['tracking']['following_last_visible_target'])
        self.assertAlmostEqual(result['tracking']['requested_lookahead_su'],original-2000)
        self.assertLess(result['tracking']['target_ground'][1],20000)

    def test_fast_visual_motion_recovers_small_turn_without_ram(self):
        from test_visual_odometry import render
        motion=rt.VisualMotion(fast=True)
        motion.prior=dict(d_lat=100.,d_fwd=1500.,d_yaw=.03)
        result=motion.estimate(render(),render((120.,1600.,.035)),2)
        self.assertTrue(result['valid'])
        self.assertAlmostEqual(result['d_fwd'],1600.,delta=130.)
        self.assertAlmostEqual(result['d_yaw'],.035,delta=.01)

    def test_sparse_current_observation_is_explicit_fallback_not_history(self):
        t=rt.RoadTracker()
        raw=dict(rows=[dict(y=88,centre=130.,half_width=50.,left=80.,visibility='left')],
                 points=[],fresh=True,e_lat=-.2,e_head=0.,target_offset=.2,target_row=88,
                 confidence=.55,recovery_direction=None)
        r=t.fuse(raw,dict(MOTION,valid=False))
        self.assertTrue(r['fresh'])
        self.assertEqual(r['tracking']['mode'],'raw_fallback')
        self.assertEqual(r['target_offset'],.2)

    def test_history_follows_kart_translation_instead_of_freezing_pixels(self):
        t=rt.RoadTracker();a=t.fuse(observation(),dict(MOTION,valid=False))
        b=t.fuse(observation(sides=()),dict(MOTION,d_lat=800.))
        self.assertTrue(a['fresh'] and b['fresh'])
        self.assertAlmostEqual(b['tracking']['target_ground'][0],-800.,delta=1)
        self.assertEqual(b['tracking']['mode'],'predicted')
        self.assertTrue(all('left' not in r and 'right' not in r for r in b['rows']))

    def test_history_expires_and_bad_motion_withdraws_old_road(self):
        t=rt.RoadTracker();t.fuse(observation(),MOTION)
        for _ in range(8):result=t.fuse(observation(sides=()),MOTION)
        self.assertFalse(result['fresh'])
        t.fuse(observation(),MOTION)
        result=t.fuse(observation(sides=()),dict(MOTION,valid=False))
        self.assertFalse(result['fresh'])

    def test_single_visible_edge_recovers_relative_centre(self):
        t=rt.RoadTracker();r=t.fuse(observation(centre=2000.,sides=('left',)),MOTION)
        self.assertTrue(r['fresh'])
        self.assertAlmostEqual(r['tracking']['target_ground'][0],2000.,delta=1)

    def test_coherent_new_road_can_replace_wrong_history(self):
        t=rt.RoadTracker();t.fuse(observation(),MOTION)
        first=t.fuse(observation(centre=8000.),MOTION)
        second=t.fuse(observation(centre=8000.),MOTION)
        self.assertGreater(first['tracking']['rejected'],0)
        self.assertAlmostEqual(first['tracking']['target_ground'][0],0.,delta=1)
        self.assertTrue(second['tracking']['reinitialized'])
        self.assertAlmostEqual(second['tracking']['target_ground'][0],8000.,delta=1)

    def test_points_beyond_screen_remain_valid_but_never_extrapolate_depth(self):
        t=rt.RoadTracker();t.fuse(observation(),MOTION)
        result=t.fuse(observation(sides=()),dict(MOTION,d_lat=20000.))
        self.assertTrue(result['fresh'])
        self.assertLess(result['tracking']['target_ground'][0],-15000)
        np.testing.assert_allclose(rt.interpolate([0,10],[1,2],[-1,5,11]),[np.nan,1.5,np.nan],equal_nan=True)

    def test_discontinuous_frame_resets_history(self):
        t=rt.RoadTracker();image=np.zeros((160,240,3),np.uint8)
        t.update(image,100,observation=observation())
        r=t.update(image,120,observation=observation(sides=()),motion=MOTION)
        self.assertFalse(r['fresh'])

    def test_conservative_mode_keeps_current_control_but_retains_local_map(self):
        t=rt.RoadTracker(rt.TrackerConfig(observation_priority=True))
        rgb=np.zeros((160,240,3),np.uint8)
        raw=observation(centre=2000.)
        r=t.update(rgb,100,observation=raw)
        self.assertEqual(r['target_offset'],raw['target_offset'])
        self.assertEqual(r['tracking']['mode'],'current_priority')
        self.assertTrue(r['map_rows'])
        self.assertFalse(r['visual_offroad'])
        rgb[151:157,108:132]=[40,220,30]
        r=t.update(rgb,104,observation=raw,motion=MOTION)
        self.assertTrue(r['visual_offroad'])


if __name__=='__main__':unittest.main()
