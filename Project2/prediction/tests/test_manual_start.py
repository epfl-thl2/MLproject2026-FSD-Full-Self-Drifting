"""Countdown restore and passive human-input handoff; synthetic Lua, not live racing."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
from test_lap_recorder import HAS_LUA, MANUAL_LUA, MOCK_LUA, consume
from Project2.prediction.collection import launch_manual
from Project2.prediction.src import lap_recorder as lap


class CheckpointTests(unittest.TestCase):
    def test_changed_state_rom_or_emulator_rejected_before_launch(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            state=root/'countdown.state';state.write_bytes(b'checkpoint')
            runtime={'rom':{'sha256':'rom'},'emulator':{'sha256':'emu'}}
            profile=dict(format='manual_countdown_v1',state_path=str(state),
                state_sha256=launch_manual.archive.sha256(state),rom_sha256='rom',emulator_sha256='emu')
            path=root/'checkpoint.json'
            path.write_text(json.dumps(profile))
            with patch.object(launch_manual.archive,'runtime_provenance',return_value=runtime):
                self.assertEqual(launch_manual.read_checkpoint(path)[1], state.resolve(strict=True))
                for field in ('state_sha256','rom_sha256','emulator_sha256'):
                    with self.subTest(field=field):
                        changed=copy.deepcopy(profile);changed[field]='different'
                        path.write_text(json.dumps(changed))
                        with self.assertRaises(ValueError): launch_manual.read_checkpoint(path)


@unittest.skipUnless(HAS_LUA,'optional lupa runtime unavailable')
class RestoreTests(unittest.TestCase):
    def setup_lua(self, output, fail=False):
        from lupa import LuaRuntime
        manifest=lap.prepare_recording(output,'restored_human',max_frames=1200)
        lua=LuaRuntime(unpack_returned_tuples=True)
        lua.globals().save_state=lambda path,frame: Path(path).write_text(f'MOCK STATE {frame}')
        lua.globals().save_image=lambda path,value: Image.new('RGB',(240,160),(value,value,value)).save(path)
        lua.execute(MOCK_LUA+MANUAL_LUA+'''
countdown=true
set_count=0
function emu:setKeys(mask)
    assert(mask==0,'automatic_driving_input')
    set_count=set_count+1;self.keys=mask
end
function emu:loadStateFile(path,flags)
    assert(flags==31);self.frame=100;self.keys=0
    return not load_failure
end
function emu:read32(address) return 0x0805167D end
function emu:read16(address) return 0 end
''')
        lua.globals().load_failure=fail
        lua.execute(launch_manual.bootstrap_text(output/'countdown.state',output/'record_lap.lua',output,100,'12345678'))
        lua.globals().dispatch('frame')
        return manifest,lua

    def test_restore_then_full_lap_preserves_every_human_input(self):
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'lap'
            manifest,lua=self.setup_lua(output)
            self.assertTrue(json.loads((output/'restore.json').read_text())['verified'])
            self.assertEqual(lua.globals().set_count,2)
            lua.execute("function emu:setKeys(_) error('human_input_overwritten_after_handoff') end")
            for _ in range(1000):
                lua.globals().manual_advance()
                self.assertEqual(lua.globals().emu['keys'],33 if lua.globals().emu.frame%3==0 else 1)
                if lua.globals().MKSC_lap.sock is None: break
            else: self.fail('Recorder did not finish')
            rows=[json.loads(line) for line in lua.globals().wire.splitlines()]
            self.assertTrue(consume(output,manifest,rows).report()['complete_lap'])

    def test_failed_restore_never_attaches_recorder(self):
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'lap'
            _,lua=self.setup_lua(output,fail=True)
            self.assertIsNone(lua.globals().MKSC_lap)
            self.assertFalse((output/'restore.json').exists())
            self.assertIn('countdown_load_failed',(output/'restore_error.txt').read_text())


if __name__=='__main__': unittest.main()
