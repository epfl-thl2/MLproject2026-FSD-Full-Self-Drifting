"""Regression cases from fresh-boot and archived Peach Circuit RAM."""
import copy
import unittest

from Project2.prediction.src import race_telemetry as race, branch_probe as probe
from test_branch_probe import example_pair, snapshot
import numpy as np


class RaceTelemetryTests(unittest.TestCase):
    def test_real_prestart_bytes_do_not_include_neighbor_flags_in_lap(self):
        state = snapshot(10)
        state['raw'].update(lap='002c7f00', track='49', course_id='04', lap_counter='7f')
        result = probe.decode_snapshot(state)['telemetry']
        self.assertEqual(result['legacy_lap'], 2005)
        self.assertEqual(result['lap'], -1)
        self.assertTrue(race.is_peach(result))

    def test_counter_crossings_and_finish(self):
        for counter, expected in ((127, -1), (128, 0), (129, 1), (130, 2), (131, 3)):
            with self.subTest(counter=counter):
                result = race.normalize(dict(course_id=4, lap_counter=counter, lap=9999))
                self.assertEqual(result['lap'], expected)

    def test_legacy_archives_remain_decodable(self):
        state = snapshot(10)
        state['raw']['lap'] = '000081c0'
        result = probe.decode_snapshot(state)['telemetry']
        self.assertEqual(result['lap'], 1)
        self.assertTrue(race.is_peach(result))

    def test_partial_extension_and_wrong_course_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Incomplete'):
            race.normalize(dict(lap=0, course_id=4))
        self.assertFalse(race.is_peach(dict(course_id=5, track=35)))

    def test_scene_identity_not_oam_controls_v3_activity(self):
        for oam in (0, 81, 113, 115, 117, 255):
            self.assertTrue(race.is_active_race(dict(scene_main=race.RACE_MAIN, lap=0, race_state=oam)))
        self.assertFalse(race.is_active_race(dict(scene_main=0, lap=0, race_state=113)))
        self.assertFalse(race.is_active_race(dict(scene_main=race.RACE_MAIN, lap=3, race_state=113)))
        self.assertFalse(race.is_active_race(dict(scene_main=race.RACE_MAIN, lap=-128, race_state=113)))
        self.assertFalse(race.is_active_race(dict(lap=0, race_state=117)))  # Legacy rules unchanged.

    def test_v3_branch_rejects_scene_exit_even_with_legacy_race_byte(self):
        pair = example_pair()
        images = [np.zeros((160, 240), dtype=np.uint8)] * 2
        for state in [pair['start'], *pair['updates'], pair['target']]:
            state['raw'].update(course_id='04', lap_counter='80', scene_main='7d160508', race_state='75')
            state.update(probe.decode_snapshot(state))
        self.assertEqual(probe.validate_pair(pair, images), [])
        pair['updates'][10]['telemetry']['scene_main'] = 0
        pair['updates'][10]['telemetry']['race_state'] = 113
        self.assertIn('not_active_race', probe.validate_pair(pair, images))

    def test_branch_uses_course_identity_and_still_rejects_changes(self):
        pair = example_pair()
        images = [np.zeros((160, 240), dtype=np.uint8)] * 2
        for state in [pair['start'], *pair['updates'], pair['target']]:
            state['raw'].update(course_id='04', lap_counter='80', track='49')
            state.update(probe.decode_snapshot(state))
        self.assertEqual(probe.validate_pair(pair, images), [])
        changed = copy.deepcopy(pair)
        changed['updates'][10]['telemetry']['course_id'] = 5
        self.assertIn('track_changed', probe.validate_pair(changed, images))
        self.assertIn('not_peach_circuit', probe.validate_pair(changed, images))


if __name__ == '__main__':
    unittest.main()
