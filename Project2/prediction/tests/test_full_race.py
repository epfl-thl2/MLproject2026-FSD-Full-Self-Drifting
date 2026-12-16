"""Three-lap endpoint and per-lap checkpoint evidence, using a synthetic Lua game."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from PIL import Image
from test_lap_recorder import HAS_LUA, MOCK_LUA, MANUAL_LUA
from Project2.prediction.src import lap_recorder as lap

RACE_LUA=r'''
local previousRead = emu.read8
function emu:read8(address)
    local relative=self.frame-135
    local lap=relative<0 and -1 or math.min(3,math.floor(relative/600))
    local cp=relative<0 and 0 or math.floor((relative%600)/75)*4
    if address==0x03003C5F then return 128+lap end
    if address==0x030023CC then return cp end
    return previousRead(self,address)
end
'''


@unittest.skipUnless(HAS_LUA,'optional Lua runtime unavailable')
class FullRaceTests(unittest.TestCase):
    def test_three_ordered_laps_and_terminal_lap_three(self):
        from lupa import LuaRuntime
        with tempfile.TemporaryDirectory() as t:
            output=Path(t)/'race'
            manifest=lap.prepare_recording(output,'race3',max_frames=2400,laps=3)
            lua=LuaRuntime(unpack_returned_tuples=True)
            lua.globals().save_state=lambda path,frame: Path(path).write_text(f'state {frame}')
            lua.globals().save_image=lambda path,value: Image.new('RGB',(240,160),(value,value,value)).save(path)
            lua.execute(MOCK_LUA+MANUAL_LUA+RACE_LUA)
            lua.execute((output/'record_lap.lua').read_text(encoding='utf-8'))
            for _ in range(2400):
                lua.globals().manual_advance()
                if lua.globals().MKSC_lap.sock is None: break
            rows=[json.loads(s) for s in lua.globals().wire.splitlines()]
            trace=lap.LapTrace(output,manifest)
            for row in rows: trace.consume(row)
            r=trace.report()
            self.assertTrue(r['complete_race'],r['reasons'])
            self.assertFalse(r['complete_lap'])  # Never hand a three-lap archive to single-lap sampling.
            self.assertEqual(r['frames'],1800)
            self.assertEqual(r['saved_images'],1801)
            self.assertEqual([x['frames'] for x in r['lap_reports']],[600]*3)
            self.assertEqual([x['lap'] for x in r['lap_reports']],[1,2,3])
            self.assertTrue(all(len(x['checkpoint_frames'])==8 for x in r['lap_reports']))
            bad=copy.deepcopy(rows)
            for row in bad:
                if row['type']=='frame' and row['raw']['lap_counter']=='81' and row['raw']['cp']=='0c':
                    row['raw']['cp']='08'
            trace=lap.LapTrace(output,manifest)
            for row in bad: trace.consume(row)
            self.assertFalse(trace.report()['complete_race'])
            self.assertFalse(trace.report()['lap_reports'][1]['complete_lap'])
            partial=lap.LapTrace(output,manifest)
            for row in rows:
                if row['type']=='frame' and row['raw']['lap_counter']=='82': break
                partial.consume(row)
            self.assertFalse(partial.report()['complete_race'])

    def test_invalid_lap_count_creates_no_output(self):
        with tempfile.TemporaryDirectory() as t:
            out=Path(t)/'invalid'
            with self.assertRaises(ValueError): lap.prepare_recording(out,'invalid',laps=2)
            self.assertFalse(out.exists())


if __name__=='__main__': unittest.main()
