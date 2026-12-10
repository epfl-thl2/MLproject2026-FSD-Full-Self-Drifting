import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from Project2.prediction.src.curve_pid import CurvePIDConfig,CurvePIDFollower,PulseThrottle,road_reference,FPS
from Project2.prediction.src import bev
from Project2.prediction.tests.test_state_session import HAS_LUA,MOCK


def perception(offset=0.,bend=0.,confidence=.9,age=0,speed=600.):
    rows=[]
    for f in np.arange(6000.,51001.,1500.):
        x=offset+bend*(f-15000.)**2
        px,y=bev.ground_to_screen(x,f)
        rows.append(dict(ground_lat=float(x),ground_fwd=float(f),ground_half_width=10800.,
                         age_frames=age,sigma_su=600.,confidence=confidence,curve_segment=0,
                         centre=float(px),y=float(y),half_width=50.,visibility='both'))
    return dict(rows=rows,map_rows=rows,tracking=dict(curve=dict(enabled=True),
                motion=dict(valid=True),speed_su_per_frame=speed,normal_half_width_su=10800.),fresh=True)


class CurvePIDTests(unittest.TestCase):
    @unittest.skipUnless(HAS_LUA,'lupa unavailable')
    def test_neutral_and_steering_only_hold_exactly_four_lua_frames(self):
        from lupa import LuaRuntime
        from Project2.prediction.src.road_bridge import write_bridge
        for mask in (0,16,32):
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/'driver.lua'
                write_bridge(path,'127.0.0.1',12345,Path(tmp)/'current.png')
                lua=LuaRuntime(unpack_returned_tuples=True)
                lua.execute(MOCK)
                lua.execute("function read_keys() for _,entry in pairs(callbacks.handlers) do if entry[1]=='keysRead' then entry[2]() end end end")
                lua.execute('frame_number=100; function emu:currentFrame() return frame_number end')
                lua.execute(path.read_text())
                lua.globals().incoming=f'LOCK 1\nSTEP {mask} 4 2\n'
                lua.eval('advance')()
                for frame in (101,102,103):
                    lua.eval('read_keys')()
                    lua.globals().frame_number=frame;lua.eval('advance')()
                    self.assertEqual(lua.globals().emu['keys'],mask)
                lua.globals().incoming='RELEASE 3\n'
                lua.eval('read_keys')()
                self.assertEqual(lua.globals().emu['keys'],mask)
                lua.globals().frame_number=104;lua.eval('advance')()
                self.assertEqual(lua.globals().emu['keys'],0)
                self.assertFalse(lua.globals().MKSC_reader.roadLocked)
                self.assertEqual(len(lua.globals().errors),0)

    def test_bridge_coasting_is_explicit_and_never_allows_conflicting_or_extra_keys(self):
        from Project2.prediction.src.road_bridge import RoadReader
        reader=RoadReader()
        for mask in (0,16,32):
            with self.assertRaises(ValueError):reader.step_keys(mask,4,100)
            with patch.object(reader,'_send',return_value=1),patch.object(reader,'_receive',return_value={'generation':0}),patch.object(reader,'read',return_value={'frame':104,'generation':0}):
                self.assertEqual(reader.step_keys(mask,4,100,allow_coast=True)[1]['frame'],104)
        for mask in (2,8,48,49,255):
            with self.assertRaises(ValueError):reader.step_keys(mask,4,100,allow_coast=True)
        with self.assertRaises(ValueError):reader.step_keys(0,8,100,allow_coast=True)

    def test_geometry_signs_and_curvature_are_mirrored(self):
        config=CurvePIDConfig()
        a=road_reference(perception(offset=1000,bend=2e-6),config,40000)
        b=road_reference(perception(offset=-1000,bend=-2e-6),config,40000)
        self.assertTrue(a['valid'] and b['valid'])
        for key in ('near_offset','target_offset','heading','curvature','pursuit_curvature'):
            self.assertAlmostEqual(a[key],-b[key])
        self.assertGreater(a['curvature'],0)

    def test_never_extrapolates_through_occlusion_or_to_vehicle_origin(self):
        p=perception();p['map_rows']=[r for r in p['map_rows'] if r['ground_fwd']<21000 or r['ground_fwd']>36000]
        r=road_reference(p,CurvePIDConfig(),48000)
        self.assertFalse(r['valid'])
        p=perception();p['map_rows']=[r for r in p['map_rows'] if r['ground_fwd']>=27000]
        self.assertFalse(road_reference(p,CurvePIDConfig(),48000)['valid'])

    def test_missing_stale_or_low_confidence_road_coasts_and_clears_history(self):
        for p in (perception(age=24),perception(confidence=.1),dict(perception(),map_rows=[])):
            controller=CurvePIDFollower()
            controller.control(perception(offset=3000),100)
            d=controller.control(p,104)
            self.assertFalse(d['usable'])
            self.assertFalse(d['perception']['fresh'])
            self.assertIsNone(d['perception']['target_row'])
            self.assertEqual(d['mask'],0)
            self.assertEqual(controller.integral,0.)
            d=controller.control(perception(offset=3000),108)
            self.assertEqual(d['derivative'],0.)

    def test_positive_offset_turns_right_and_slew_is_limited(self):
        controller=CurvePIDFollower()
        previous=0.;right_seen=False
        for frame in range(100,140,4):
            d=controller.control(perception(offset=7000),frame)
            self.assertGreaterEqual(d['u'],0)
            self.assertLessEqual(abs(d['u']-previous),controller.config.steer_rate*4/FPS+1e-9)
            previous=d['u'];right_seen |= bool(d['mask']&16)
            self.assertFalse(d['mask']&32)
        self.assertTrue(right_seen)

    def test_integral_does_not_wind_up_when_saturated_or_unreliable(self):
        controller=CurvePIDFollower(CurvePIDConfig(ki=.5))
        for frame in range(100,300,4):controller.control(perception(offset=30000),frame)
        self.assertEqual(controller.integral,0.)
        for frame in range(300,380,4):controller.control(perception(offset=1000,confidence=.3),frame)
        self.assertEqual(controller.integral,0.)

    def test_integral_uses_seconds_and_logged_terms_match_raw_output(self):
        c=CurvePIDFollower(CurvePIDConfig(kp=.2,ki=.5,kd=0,heading_weight=0,near_weight=0))
        d=c.control(perception(offset=1080),100)
        self.assertAlmostEqual(c.integral,.1*4/FPS)
        d=c.control(perception(offset=1080),104)
        terms=d['pid']
        self.assertAlmostEqual(terms['raw'],terms['p']+terms['i']+terms['d']+terms['feedforward'])
        self.assertAlmostEqual(terms['i'],.5*.1*4/FPS)

    def test_fixed_dt_derivative_filter_and_frame_jump_reset(self):
        c=CurvePIDFollower(CurvePIDConfig(near_weight=0,heading_weight=0))
        c.control(perception(),100)
        d=c.control(perception(offset=1080),104)
        dt=4/FPS
        self.assertAlmostEqual(d['derivative'],.1/(c.config.derivative_tau+dt))
        d=c.control(perception(offset=3000),120)
        self.assertEqual(d['derivative'],0.)
        self.assertTrue(d['pid']['reset'])

    def test_curvature_and_uncertainty_regulate_acceleration(self):
        c=CurvePIDFollower()
        straight=c.control(perception(speed=1000),100)
        bend=c.control(perception(bend=2e-5,speed=1000),104)
        self.assertGreater(straight['pid']['throttle_duty'],bend['pid']['throttle_duty'])
        self.assertFalse(bend['pid']['accelerating'])
        self.assertFalse(bend['mask']&1)
        uncertain=c.control(perception(confidence=.3,speed=None),108)
        self.assertFalse(uncertain['pid']['accelerating'])

    def test_reference_does_not_modify_input_and_logs_are_json_finite(self):
        p=perception(bend=2e-6);original=copy.deepcopy(p)
        d=CurvePIDFollower().control(p,100)
        json.dumps(d,allow_nan=False)
        self.assertEqual(p,original)

    def test_throttle_realizes_fractional_duty_on_four_frame_decisions(self):
        throttle=PulseThrottle(CurvePIDConfig())
        commands=[throttle.command(350,350,True) for _ in range(100)]
        self.assertEqual(sum(x['accelerating'] for x in commands),35)
        self.assertTrue(all(abs(x['throttle_duty']-.35)<1e-9 for x in commands))
        self.assertTrue(all(0<=x['throttle_accumulator']<1 for x in commands))

    def test_normal_cruising_retains_previous_accelerate_or_coast_policy(self):
        throttle=PulseThrottle(CurvePIDConfig())
        for speed in (None,0.,600.,1000.,1050.):
            self.assertTrue(throttle.command(speed,1050,False)['accelerating'])
        self.assertFalse(throttle.command(1100,1050,False)['accelerating'])

    def test_low_speed_boost_has_hysteresis_and_overspeed_releases_A(self):
        throttle=PulseThrottle(CurvePIDConfig())
        self.assertTrue(throttle.command(280,350,True)['low_speed_boost'])
        self.assertTrue(throttle.command(350,350,True)['low_speed_boost'])
        d=throttle.command(420,350,True)
        self.assertFalse(d['low_speed_boost'])
        self.assertEqual(d['throttle_duty'],0.)
        self.assertFalse(d['accelerating'])
        # Above the low threshold again: no immediate boost chatter.
        self.assertFalse(throttle.command(340,350,True)['low_speed_boost'])

    def test_unknown_visual_speed_is_low_duty_not_assumed_zero(self):
        throttle=PulseThrottle(CurvePIDConfig())
        commands=[throttle.command(None,350,True) for _ in range(8)]
        self.assertEqual(sum(x['accelerating'] for x in commands),2)
        self.assertTrue(all(x['throttle_reason']=='visual_speed_unknown' for x in commands))
        self.assertTrue(all(not x['low_speed_boost'] for x in commands))

    def test_supported_uncertain_curve_keeps_moving_with_pulsed_A(self):
        c=CurvePIDFollower()
        commands=[c.control(perception(confidence=.3,speed=100),100+4*i) for i in range(16)]
        self.assertEqual(sum(bool(d['mask']&1) for d in commands),12)
        self.assertTrue(all(d['pid']['target_speed_su_per_frame']==350 for d in commands))
        self.assertEqual(c.integral,0.)

    @staticmethod
    def sparse_visible_road():
        p=perception(speed=100)
        p['tracking']['mode']='current_priority'
        p.update(map_rows=[],target_offset=-.7,confidence=.55,target_row=88,visual_offroad=False)
        p['rows']=[dict(y=y,right=170.,centre=90.,confidence=.55,age_frames=0) for y in (88,92)]
        return p

    def test_fresh_sparse_edges_enable_creep_and_do_not_reset_throttle_phase(self):
        c=CurvePIDFollower();p=self.sparse_visible_road()
        commands=[c.control(p,100+4*i) for i in range(16)]
        self.assertEqual(sum(bool(d['mask']&1) for d in commands),12)
        self.assertTrue(all(d['mode']=='curve_creep' and d['usable'] for d in commands))
        self.assertTrue(any(d['mask']&32 for d in commands))
        self.assertTrue(all(abs(d['u'])<=.5 for d in commands))
        self.assertTrue(all(not d['pid']['reference']['valid'] for d in commands))
        json.dumps(commands,allow_nan=False)

    def test_stale_missing_or_offroad_edges_do_not_trigger_creep(self):
        for update in (dict(fresh=False),dict(rows=[]),dict(visual_offroad=True),dict(target_offset=2.)):
            c=CurvePIDFollower();p=self.sparse_visible_road();p.update(update)
            d=c.control(p,100)
            self.assertEqual(d['mask'],0)
            self.assertEqual(d['mode'],'curve_lost_coast')

    def test_creep_to_full_curve_resets_D_and_lost_state_resets_A_phase(self):
        c=CurvePIDFollower();p=self.sparse_visible_road()
        c.control(p,100)
        d=c.control(perception(offset=2000),104)
        self.assertTrue(d['pid']['reset'])
        self.assertEqual(d['derivative'],0.)
        c.control(dict(perception(),map_rows=[]),108)
        self.assertEqual(c.throttle.accumulator,0.)

    def test_minimum_speed_configuration_validation(self):
        for args in (dict(minimum_speed=500),dict(speed_hysteresis=400),dict(throttle_boost_duty=1),dict(throttle_unknown_duty=0)):
            with self.assertRaises(ValueError):CurvePIDConfig(**args)


if __name__=='__main__':unittest.main()
