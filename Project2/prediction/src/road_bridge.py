"""Opt-in lockstep adapter for RGB control; original bridge remains untouched.

The generated Lua waits inside a completed-frame callback while Python thinks.
LOCK enables this only after auto-menu has finished. RELEASE/CLOSE/peer EOF
exit the wait and clear keys. Stop the Python driver to release a stalled game.
"""
import time
from .race_telemetry import RaceReader, MEMORY_FIELDS
from Project2.SupervisedLearning.src import common


def _replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError('Base bridge template changed; review lockstep adapter')
    return source.replace(old,new,1)


def write_bridge(path, host, port, screenshot_path, start_locked=False):
    common.observation.write_lua_bridge(path=path,host=host,port=port,
        screenshot_path=screenshot_path,state_path=path.parent/'unused.state',fields=MEMORY_FIELDS)
    source=path.read_text(encoding='utf-8')
    source=_replace_once(source,'bridge.stepFramesRemaining = frames',
        'bridge.stepFramesRemaining = 360\n        if bridge.roadLocked then bridge.roadFrames = frames end')
    source=_replace_once(source,'if op == "READ" then',
        'if op == "LOCK" then\n        bridge.roadLocked = true\n        bridge.roadFrames = 0\n'
        '        respond("MKSC_ACK " .. request .. " LOCK " .. bridge.generation)\n    elseif op == "READ" then')
    source=_replace_once(source,'elseif op == "RELEASE" then',
        'elseif op == "RELEASE" then\n        bridge.roadLocked = false\n        bridge.roadFrames = 0')
    source=_replace_once(source,'bridge.input = bridge.input .. chunk',
        'if chunk == "" then fail("peer_closed"); return end\n            bridge.input = bridge.input .. chunk')
    source=_replace_once(source,'local ok, message = pcall(tick)',
        '''local ok, message = pcall(function()
            if bridge.roadLocked and (bridge.roadFrames or 0) > 0 then
                bridge.roadFrames = bridge.roadFrames - 1
            end
            repeat
                tick()
            until not bridge.sock or not bridge.roadLocked or (bridge.roadFrames or 0) > 0
        end)''')
    source=_replace_once(source,'bridge.generation = bridge.generation + 1',
        'bridge.generation = bridge.generation + 1\n        bridge.roadLocked = false\n        bridge.roadFrames = 0')
    if start_locked:
        source+='\nMKSC_reader.roadLocked = true\nMKSC_reader.roadFrames = 0\n'
    path.write_text(source,encoding='utf-8')
    return path


class RoadReader(RaceReader):
    def lock(self):
        return self._receive(self._send('LOCK'))

    def prime_checkpoint(self,saved_frame):
        """Normalize load-callback scheduling to exactly one neutral frame after save."""
        state=self.read()
        if state['frame']==saved_frame:
            acknowledgement=self._receive(self._send('STEP 0 1'))
            state=self.read()
            if state['generation']!=acknowledgement['generation']:
                raise RuntimeError('Reset during checkpoint normalization')
        if state['frame']!=saved_frame+1:
            raise RuntimeError(f'Checkpoint boundary mismatch: saved={saved_frame}, actual={state["frame"]}')
        return state

    def step_keys(self, mask, frames, start_frame=None, *, allow_coast=False):
        allowed=(0,1,16,17,32,33) if allow_coast else (1,17,33)
        if frames != 4 or mask not in allowed:
            raise ValueError('Road driver accepts A/A+Left/A+Right for exactly four frames; neutral/steer-only require allow_coast')
        start = self.read()['frame'] if start_frame is None else int(start_frame)
        acknowledgement = self._receive(self._send(f'STEP {mask} {frames}'))
        deadline = time.monotonic()+self.timeout
        while time.monotonic()<deadline:
            state=self.read()
            if state['generation']!=acknowledgement['generation']:
                raise RuntimeError('Emulator reset during locked action')
            if state['frame']>start+frames:
                raise RuntimeError('Lockstep frame overshoot')
            if state['frame']==start+frames:
                return start,state
        raise TimeoutError('Lockstep action timed out')
