import copy
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
import torch
from Project2.prediction.src import command_forecast as cf
from Project2.prediction.src.road_follow import RoadFollower,RoadFollowConfig


def records(n=100):
    return [dict(frame=i*4,mask=33 if 12<=i<24 and i%2==0 else 1,u=-.5 if 12<=i<24 else 0,
                 perception=dict(fresh=True,rows=[dict(y=88,centre=120+i,half_width=50,left=70+i,right=170+i)]))
            for i in range(n)]


class ForecastTests(unittest.TestCase):
    def test_initial_state_group_and_duplicate_content_cannot_cross_split(self):
        from Project2.prediction.training.train_commands import validate_split
        source=[dict(group='same_countdown',sha256='original')]
        for other in (dict(group='same_countdown',sha256='different'),dict(group='new_name',sha256='original')):
            with self.assertRaises(ValueError): validate_split(source,[other])
        validate_split(source,[dict(group='fresh_race',sha256='new_content')])

    def test_segments_bridge_pulses_but_never_opposite_commands(self):
        r=[dict(frame=i*4,mask=m) for i,m in enumerate([33,1,33,17,1,17,33,1,33])]
        groups=cf.turn_segments(r)
        self.assertEqual([g['direction'] for g in groups],[1,2,1])
        self.assertEqual([(g['start_frame'],g['end_frame']) for g in groups],[(0,12),(12,24),(24,36)])

    def test_features_exclude_ram_actions_and_future_frames(self):
        r=records();x,y,*_=cf.examples(r)
        changed=copy.deepcopy(r)
        for row in changed:
            row.update(cp=999,lap=2,speed_raw=99999,u=.9,mask=17)
        for row in changed[5:]: row['perception']['rows'][0]['centre']=0
        nx,ny,*_=cf.examples(changed)
        np.testing.assert_array_equal(x[0],nx[0])  # frame 16 sees only 0,8,16
        self.assertFalse(np.array_equal(y[0],ny[0]))

    def test_causal_stream_matches_offline_and_resets_on_gap(self):
        with tempfile.TemporaryDirectory() as temp:
            torch.manual_seed(1);net=cf.CommandNet().eval();width=len(cf.ROWS)*4*len(cf.HISTORY)
            path=Path(temp)/'model.pt'
            torch.save(dict(format=cf.FORMAT,weights=net.state_dict(),mean=[0.]*width,scale=[1.]*width,
                            history=list(cf.HISTORY),horizons=list(cf.HORIZONS)),path)
            f=cf.Forecaster(path);r=records();x,*_=cf.examples(r)
            for row in r[:5]: out=f.update(row['perception'],row['frame'])
            with torch.no_grad(): expected=net(torch.from_numpy(x[:1]))[0].softmax(-1)[0].numpy()
            np.testing.assert_allclose(out['probabilities'],expected,atol=1e-6)
            self.assertFalse(f.update(r[10]['perception'],r[10]['frame'])['ready'])

    def test_future_hint_does_not_become_immediate_action_and_marks_censoring(self):
        prob=np.tile([.9,.05,.05],(len(cf.HORIZONS),1));prob[6:]=[.05,.9,.05]
        d=cf.describe(prob,np.zeros(len(cf.HORIZONS)))
        self.assertEqual(d['current'],'straight')
        self.assertEqual(d['forecast']['in_frames'],24)
        self.assertTrue(d['forecast']['duration_censored'])
        actuator=RoadFollower(RoadFollowConfig())
        self.assertEqual(actuator.actuate(d['current_u'])[0],1)

    def test_corrupt_archive_is_rejected(self):
        with patch('Project2.prediction.src.recording_archive.verify_archive',return_value=dict(passed=False,failures=['trace'])):
            with self.assertRaisesRegex(ValueError,'integrity'): cf.load_demonstration(Path('unused'))


if __name__=='__main__': unittest.main()
