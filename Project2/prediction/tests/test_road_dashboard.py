import base64
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from PIL import Image
from Project2.prediction.src.road_dashboard import DashboardPublisher, active_mask, keys_text


class DashboardTests(unittest.TestCase):
    def test_key_directions_and_stale_or_finished_are_not_lit(self):
        self.assertEqual(keys_text(17),'A + →')
        self.assertEqual(keys_text(33),'A + ←')
        data=dict(status='driving',decision=dict(mask=17),actual_keys=33)
        self.assertEqual(active_mask(data),17)
        self.assertEqual(active_mask(data,stale=True),0)
        self.assertEqual(active_mask(dict(data,status='complete')),0)
        self.assertEqual(active_mask(dict(data,status='finishing')),0)

    def test_frame_image_and_action_readback_stay_distinct_and_final_persists(self):
        with tempfile.TemporaryDirectory() as t,patch('Project2.prediction.src.road_dashboard.subprocess.Popen'):
            publisher=DashboardPublisher(t)
            rgb=np.full((160,240,3),[20,100,230],np.uint8)
            decision=dict(frame=100,frame_after=104,mask=17)
            publisher.publish('driving',state=dict(frame=104,keys=17),decision=decision,rgb=rgb,force=True)
            data=json.loads((Path(t)/'dashboard.json').read_text(encoding='utf-8'))
            self.assertEqual(data['image_frame'],100)
            self.assertEqual(data['state']['frame'],104)
            im=Image.open(io.BytesIO(base64.b64decode(data['image_png'])))
            np.testing.assert_array_equal(np.array(im),rgb)
            publisher.publish('complete',summary=dict(emulator_seconds=28.36),force=True)
            final=json.loads((Path(t)/'dashboard.json').read_text(encoding='utf-8'))
            self.assertEqual(final['image_png'],data['image_png'])
            self.assertEqual(active_mask(final),0)
            self.assertEqual(final['summary']['emulator_seconds'],28.36)


if __name__=='__main__': unittest.main()
