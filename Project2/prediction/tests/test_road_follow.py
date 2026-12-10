"""RGB signs, bounded memory, pulsed keys, exact Lua stepping and cleanup."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from Project2.prediction.src import road_edges, road_bridge
from Project2.prediction.src.road_follow import RoadFollowConfig, RoadFollower
from Project2.prediction.control.autodrive_road import main, recorded_lap_decisions
from Project2.prediction.tests.test_state_session import HAS_LUA, MOCK


def road(left=50,right=190):
    rgb=np.full((160,240,3),[40,220,30],np.uint8)
    rgb[:,left:right]=[165,165,181]
    rgb[:,left:left+2]=255; rgb[:,right-2:right]=255
    return rgb


def observation(lat=0.,head=0.,target=0.,recovery=None):
    return dict(fresh=True,e_lat=lat,e_head=head,target_offset=target,confidence=1.,recovery_direction=recovery)


class RoadTests(unittest.TestCase):
    def test_checkpoint_normalization_advances_only_one_neutral_frame(self):
        reader=road_bridge.RoadReader()
        with patch.object(reader,'read',side_effect=[dict(frame=100,generation=0),dict(frame=101,generation=0)]),patch.object(reader,'_send',return_value=1) as send,patch.object(reader,'_receive',return_value=dict(generation=0)):
            self.assertEqual(reader.prime_checkpoint(100)['frame'],101)
            send.assert_called_once_with('STEP 0 1')
        with patch.object(reader,'read',return_value=dict(frame=102,generation=0)):
            with self.assertRaisesRegex(RuntimeError,'boundary mismatch'): reader.prime_checkpoint(100)

    def test_color_edges_include_white_lines_and_not_gray_shadow(self):
        points=road_edges.detect_edges(road(),(88,))
        self.assertEqual([p['x'] for p in points],[49.5,189.5])
        self.assertFalse(road_edges.grass_mask(np.array([[[148,189,173]]],np.uint8))[0,0])

    def test_one_edge_inference_and_missing_evidence(self):
        widths={str(y):70 for y in range(84,145,4)}
        result=road_edges.control_observation(road(),widths)
        self.assertTrue(result['fresh'])
        self.assertAlmostEqual(result['e_lat'],.5/70)
        self.assertTrue(any(r['visibility']!='both' for r in result['rows']))
        shifted=road_edges.control_observation(road(15,95),{str(y):40 for y in range(84,145,4)})
        self.assertGreater(shifted['e_lat'],0)
        self.assertEqual(shifted['recovery_direction'],-1)
        blank=np.full((160,240,3),[40,220,30],np.uint8)
        self.assertFalse(road_edges.control_observation(blank)['fresh'])
        with self.assertRaises(ValueError): road_edges.control_observation(blank[:,:,0])

    def test_controller_signs_and_always_accelerates(self):
        f=RoadFollower()
        results=[f.control(observation(lat=1.),{}) for _ in range(12)]
        self.assertTrue(all(r['u']<0 and r['mask'] in (1,33) for r in results))
        self.assertTrue(any(r['mask']==33 for r in results))
        f=RoadFollower()
        results=[f.control(observation(head=1.,target=.7),{}) for _ in range(12)]
        self.assertTrue(all(r['u']>0 and r['mask'] in (1,17) for r in results))

    def test_heading_geometry(self):
        points=[]
        for y in range(84,145,4):
            centre=120+(104-y)*.5
            for side,x in [('left',centre-50),('right',centre+50)]:
                points.append(dict(y=y,side=side,x=x,status='edge'))
        with patch.object(road_edges,'detect_edges',return_value=points):
            r=road_edges.control_observation(road())
        self.assertGreater(r['e_head'],0)

    def test_kart_mask_endpoints_are_not_fresh_road_evidence(self):
        points=[dict(y=y,side=side,x=x,status='edge')
                for y in range(108,145,4) for side,x in [('left',94.5),('right',138.5)]]
        with patch.object(road_edges,'detect_edges',return_value=points):
            r=road_edges.control_observation(road())
        self.assertFalse(r['fresh'])
        self.assertTrue(all('right' not in row for row in r['rows']))

    def test_pulses_hysteresis_and_turn_cap(self):
        f=RoadFollower(RoadFollowConfig(k_lat=0,k_look=1,k_head=0,k_d=0,smoothing=1))
        masks=[f.control(observation(target=.5),{})['mask'] for _ in range(8)]
        self.assertEqual(masks,[1,17,1,17,1,17,1,17])
        f.control(observation(target=-.1),{})
        self.assertEqual(f.direction,1)
        f.control(observation(target=-.4),{})
        self.assertEqual(f.direction,-1)
        masks=[f.control(observation(target=1),{})['mask'] for _ in range(12)]
        self.assertIn(1,masks)
        self.assertNotIn(33,masks)

    def test_recovery_and_bounded_loss(self):
        f=RoadFollower()
        self.assertGreater(f.control(observation(target=-.2,recovery=1),{'terrainType':4})['u'],0)
        missing=dict(fresh=False,e_lat=None,e_head=None,target_offset=None,confidence=0)
        results=[f.control(missing,{'terrainType':4}) for _ in range(6)]
        self.assertEqual([r['mode'] for r in results],['held']*4+['lost_straight']*2)
        self.assertEqual(results[-1]['mask'],1)
        self.assertEqual(results[-1]['u'],0)
        self.assertEqual(RoadFollower().control(missing,{})['mode'],'lost_straight')

    def test_invalid_config(self):
        for args in (dict(smoothing=0),dict(k_d=float('nan')),dict(decision_frames=8),dict(max_hold_decisions=1.5)):
            with self.assertRaises(ValueError): RoadFollowConfig(**args)

    def test_lookahead_row_change_does_not_become_angular_velocity(self):
        follower=RoadFollower(RoadFollowConfig(k_lat=0,k_look=1,k_head=0,k_d=10,smoothing=1))
        follower.control(dict(observation(target=.1),target_row=88),{})
        result=follower.control(dict(observation(target=.2),target_row=100),{})
        self.assertTrue(result['derivative_reset_for_target'])
        self.assertEqual(result['derivative'],0)
        self.assertAlmostEqual(result['u'],.2)

    def test_reader_rejects_overshoot_and_reset(self):
        reader=road_bridge.RoadReader()
        with patch.object(reader,'_send',return_value=1),patch.object(reader,'_receive',return_value={'generation':0}),patch.object(reader,'read',return_value={'frame':104,'generation':0}):
            self.assertEqual(reader.step_keys(1,4,100)[1]['frame'],104)
        for state in ({'frame':105,'generation':0},{'frame':104,'generation':1}):
            with patch.object(reader,'_send',return_value=1),patch.object(reader,'_receive',return_value={'generation':0}),patch.object(reader,'read',return_value=state):
                with self.assertRaises(RuntimeError): reader.step_keys(1,4,100)

    def test_connection_failure_releases_and_never_claims_lap(self):
        class FakeReader:
            releases=0
            def __init__(self,**kwargs): self.port=12345; self.timeout=1
            def start(self): pass
            def wait_for_mgba(self,timeout): raise TimeoutError('synthetic connect timeout')
            def release(self): FakeReader.releases+=1
            def close(self): pass
        with tempfile.TemporaryDirectory() as t,patch('Project2.prediction.control.autodrive_road.road_bridge.RoadReader',FakeReader),patch('Project2.prediction.control.autodrive_road.archive.runtime_provenance',return_value=None),patch('builtins.print'):
            out=Path(t)/'new'
            code=main(['--output',str(out),'--race-id','test_rgb','--auto-menu','--connect-timeout','.1'])
            report=json.loads((out/'provenance/autodrive_summary.json').read_text())
            self.assertEqual(code,1)
            self.assertFalse(report['complete_lap'])
            self.assertIn('synthetic connect timeout',report['failure'])
            self.assertGreater(FakeReader.releases,0)
            self.assertIn('peach_menu.lua',(out/'bootstrap.lua').read_text())

    def test_incomplete_lap_null_boundary_does_not_break_failure_summary(self):
        logs=[dict(frame=f) for f in (99,100,104,108)]
        self.assertEqual(recorded_lap_decisions(logs,dict(start_frame=100,end_frame=None)),[])
        self.assertEqual(recorded_lap_decisions(logs,dict(start_frame=100,end_frame=108)),logs[1:3])

    @unittest.skipUnless(HAS_LUA,'lupa unavailable')
    def test_checkpoint_bridge_starts_locked_before_first_python_request(self):
        from lupa import LuaRuntime
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'driver.lua'
            road_bridge.write_bridge(path,'127.0.0.1',12345,Path(t)/'current.png',start_locked=True)
            lua=LuaRuntime(unpack_returned_tuples=True);lua.execute(MOCK)
            lua.execute(path.read_text())
            self.assertTrue(lua.globals().MKSC_reader.roadLocked)
            self.assertEqual(lua.globals().MKSC_reader.roadFrames,0)
            lua.globals().incoming='READ 1\nSTEP 1 4 2\n'
            lua.eval('advance')()
            self.assertEqual(lua.globals().MKSC_reader.roadFrames,4)
            self.assertEqual(len(lua.globals().errors),0)

    @unittest.skipUnless(HAS_LUA,'lupa unavailable')
    def test_lua_lockstep_read_shot_do_not_advance_and_release_unblocks(self):
        from lupa import LuaRuntime
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'driver.lua'
            road_bridge.write_bridge(path,'127.0.0.1',12345,Path(t)/'current.png')
            lua=LuaRuntime(unpack_returned_tuples=True)
            lua.execute(MOCK)
            lua.execute('frame_number=100; shot_frame=nil; function emu:currentFrame() return frame_number end; function emu:screenshot(_) shot_frame=frame_number end')
            lua.execute(path.read_text())
            lua.globals().incoming='LOCK 1\nREAD 2\nSHOT 3\nSTEP 1 4 4\n'
            lua.eval('advance')()
            self.assertEqual(lua.globals().shot_frame,100)
            self.assertEqual(lua.globals().MKSC_reader.roadFrames,4)
            for frame in (101,102,103):
                lua.globals().frame_number=frame; lua.eval('advance')()
            lua.globals().incoming='READ 5\nSHOT 6\nRELEASE 7\n'
            lua.globals().frame_number=104; lua.eval('advance')()
            self.assertEqual(lua.globals().shot_frame,104)
            self.assertFalse(lua.globals().MKSC_reader.roadLocked)
            self.assertEqual(lua.globals().emu['keys'],0)
            self.assertEqual(len(lua.globals().errors),0)


if __name__=='__main__': unittest.main()
