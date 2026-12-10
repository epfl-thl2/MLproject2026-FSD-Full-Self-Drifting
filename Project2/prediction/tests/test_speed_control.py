import copy,json,unittest
import numpy as np
from Project2.prediction.src.speed_control import YawRateServo,SpeedAwareFollower,SpeedControlConfig
from Project2.prediction.tests.test_minimap import asset,image
from Project2.prediction.tests.test_minimap_local import scene

MODEL=dict(accel_rad_per_frame2=.0013455,coast_drag_rad_per_frame2=.0014048,delay_frames=1,max_target_rate_rad_per_frame=.015708)


class SpeedControlTests(unittest.TestCase):
    def test_release_predicts_remaining_rotation_and_never_accelerates_overshoot(self):
        s=YawRateServo(MODEL);s.rate=.012;s.queue=[1]
        action=s.choose(0.)
        self.assertNotEqual(action,1)
        s.commit(action);self.assertLess(s.rate,.012)
        self.assertGreater(s.predicted_mean,0.)

    def test_inner_controller_tracks_rate_and_stops_with_bounded_commands(self):
        s=YawRateServo(MODEL);means=[]
        for i in range(40):
            action=s.choose(.006);self.assertIn(action,(-1,0,1));s.commit(action);means.append(s.predicted_mean)
        self.assertLess(abs(np.mean(means[-20:])-.006),.0015)
        for _ in range(4):s.commit(s.choose(0.))
        self.assertLess(abs(s.rate),.001)

    def test_frame_gap_resets_prediction_history(self):
        s=YawRateServo(MODEL);s.observe({},100);s.commit(1);s.observe({},140)
        self.assertEqual(s.rate,0.);self.assertEqual(s.queue,[0])

    def test_speed_changes_target_rate_and_lookahead_without_changing_detection(self):
        results=[]
        for speed in (300.,600.):
            p,raw=scene(offset=0.,bend=3e-6);p['tracking']['speed_su_per_frame']=speed
            before=copy.deepcopy((p,raw))
            f=SpeedAwareFollower(asset(),response=MODEL)
            for frame in (100,104,108):d=f.control(image(),p,raw,frame)
            self.assertTrue(d['rate_control']['active']);self.assertIn(d['mask'],(0,1,16,17,32,33))
            self.assertEqual((p,raw),before);json.dumps(d,allow_nan=False);results.append(d['rate_control'])
        self.assertLess(results[0]['lookahead'],results[1]['lookahead'])
        self.assertLess(results[0]['desired_rate'],results[1]['desired_rate'])

    def test_invalid_response_and_policy_are_rejected(self):
        with self.assertRaises(ValueError):SpeedAwareFollower(asset(),response=dict(MODEL,delay_frames=99))
        with self.assertRaises(ValueError):SpeedControlConfig(near_weight=2)

    def test_startup_keeps_existing_control_until_motion_is_established(self):
        p,raw=scene();p['tracking']['speed_su_per_frame']=0.
        f=SpeedAwareFollower(asset(),response=MODEL)
        d=f.control(image(),p,raw,100)
        self.assertFalse(d['rate_control']['active']);self.assertEqual(d['mode'],'hybrid_curve')


if __name__=='__main__':unittest.main()
