"""USA AMKE race telemetry; legacy archive bytes remain interpretable.

0x03003621 is the race course byte (Peach Circuit=4).
The player lap counter is one byte at 0x03003C5F: 0x7f before the
first crossing, 0x80..0x82 racing, 0x83 finished. See docs/desktop_recovery.md.
The old four-byte BCD lap and background-buffer track are retained as evidence.
"""
from Project2.SupervisedLearning.src import common

SCHEMA = 'mksc_race_v3'
V2_FIELDS = {'course_id': (0x03003621, '|u1'), 'lap_counter': (0x03003C5F, '|u1')}
# gSceneState.sceneMainFunc, pointing to USA race_main (Thumb address).
# The legacy race_state byte is OAM graphics memory, not a scene identity.
RACE_MAIN = 0x0805167D
EXTRA_FIELDS = {**V2_FIELDS, 'scene_main': (0x03002E20, '<u4')}
MEMORY_FIELDS = {**common.rl_config.MEMORY_FIELDS, **EXTRA_FIELDS}


def normalize(state):
    result = dict(state)
    present = set(V2_FIELDS).intersection(result)
    if (present and present != set(V2_FIELDS)) or ('scene_main' in result and not present):
        raise ValueError('Incomplete race telemetry extension')
    if present:
        result['legacy_lap'] = result['lap']
        result['lap'] = result['lap_counter'] - 128
    return result


def is_peach(state):
    return state['course_id'] == 4 if 'course_id' in state else state['track'] == 35


def is_active_race(state):
    if 'scene_main' in state:
        return state['scene_main'] == RACE_MAIN and -1 <= state['lap'] < 3
    return state['race_state'] in (113, 115)


def course_identity(state):
    return ('course_id', state['course_id']) if 'course_id' in state else ('legacy_track', state['track'])


class RaceReader(common.FixedFrameReader):
    def __init__(self, **kwargs):
        super().__init__(fields=MEMORY_FIELDS, **kwargs)

    def read(self):
        return normalize(super().read())
