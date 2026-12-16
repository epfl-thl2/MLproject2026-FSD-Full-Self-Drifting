"""Training-free RGB road following, with bounded temporal memory and pulse steering."""
from dataclasses import dataclass, asdict
import math
import numpy as np
from . import road_edges


@dataclass(frozen=True)
class RoadFollowConfig:
    decision_frames: int = 4
    lookahead_row: int = 88
    k_lat: float = .15
    k_look: float = 2.
    k_head: float = 0.
    k_d: float = 10.
    smoothing: float = .6
    max_hold_decisions: int = 4
    deadband_enter: float = .08
    deadband_exit: float = .03
    reversal_threshold: float = .12
    pulse_threshold: float = 1.
    recovery_u: float = .7
    max_steer_decisions: int = 5

    def __post_init__(self):
        values = asdict(self)
        if not all(math.isfinite(v) for v in values.values()):
            raise ValueError('Nonfinite controller parameter')
        if any(v < 0 for v in values.values()) or not 0 < self.smoothing <= 1:
            raise ValueError('Invalid controller parameter')
        if not 0 <= self.deadband_exit < self.deadband_enter < self.reversal_threshold <= 1:
            raise ValueError('Require exit < enter < reversal thresholds <= 1')
        if self.decision_frames != 4 or self.pulse_threshold <= 0 or self.max_steer_decisions < 1 or not 0 < self.recovery_u <= 1:
            raise ValueError('Controller requires 4-frame cadence and positive steering limits')
        if any(int(getattr(self,k)) != getattr(self,k) for k in ('decision_frames','max_hold_decisions','max_steer_decisions')):
            raise ValueError('Decision limits must be integers')
        if self.lookahead_row not in range(84,105,4):
            raise ValueError('lookahead_row must be a scanline from 84 to 104')


class RoadFollower:
    def __init__(self, config=None, half_widths=None):
        self.config = config or RoadFollowConfig()
        self.half_widths = half_widths or {}
        self.filtered = None
        self.previous_error = None
        self.previous_target_row = None
        self.last_u = 0.
        self.lost = 0
        self.accumulator = 0.
        self.direction = 0
        self.steer_run = 0
        self.last_mask = 1

    def update(self, rgb, state=None):
        return self.control(road_edges.control_observation(rgb, self.half_widths,
                            lookahead_row=self.config.lookahead_row), state or {})

    def control(self, perception, state):
        c = self.config
        raw = dict(perception)
        fresh = bool(raw.get('fresh') and all(raw.get(k) is not None and np.isfinite(raw[k])
                                             for k in ('e_lat','e_head','target_offset')))
        derivative, error, recovery, target_changed = 0., None, False, False
        if fresh:
            target_row=raw.get('target_id',raw.get('target_row'))
            target_changed=(target_row is not None and self.previous_target_row is not None
                            and target_row!=self.previous_target_row)
            restarting = self.lost > 0 or target_changed or raw.get('reset_derivative',False)
            self.previous_target_row=target_row
            self.lost = 0
            now = {k: float(raw[k]) for k in ('e_lat','e_head','target_offset')}
            if self.filtered is None or restarting:
                self.filtered = now
                self.previous_error = None
            else:
                self.filtered = {k: c.smoothing*now[k]+(1-c.smoothing)*self.filtered[k] for k in now}
            error = -c.k_lat*self.filtered['e_lat'] + c.k_look*self.filtered['target_offset'] + c.k_head*self.filtered['e_head']
            derivative = error-self.previous_error if self.previous_error is not None else 0.
            self.previous_error = error
            u = float(np.clip(error+c.k_d*derivative, -1, 1))
            direction = raw.get('recovery_direction')
            if state.get('terrainType') == 4 or direction is not None:
                # Prefer an actual visible road edge. If only a centre estimate
                # exists, use its sign; never hard-code left/right recovery.
                direction = direction or int(np.sign(raw['target_offset']))
                if direction:
                    u = float(direction*c.recovery_u)
                    recovery = True
            self.last_u = u
            mode = 'fresh'
        else:
            self.lost += 1
            u = self.last_u if self.filtered is not None and self.lost <= c.max_hold_decisions else 0.
            mode = 'held' if self.filtered is not None and self.lost <= c.max_hold_decisions else 'lost_straight'
            if mode == 'lost_straight':
                self.accumulator = 0.
                self.direction = 0
                self.previous_error = None
        mask,capped=self.actuate(u)
        return dict(perception=raw, fresh=fresh, usable=mode != 'lost_straight', mode=mode,
                    consecutive_lost=self.lost, filtered=self.filtered.copy() if self.filtered else None,
                    confidence=float(raw.get('confidence',0.)) if fresh else (0.25 if mode=='held' else 0.),
                    e_lat=self.filtered['e_lat'] if self.filtered else None,
                    e_head=self.filtered['e_head'] if self.filtered else None,
                    target_offset=self.filtered['target_offset'] if self.filtered else None,
                    error=error, derivative=derivative, derivative_reset_for_target=target_changed,recovery=recovery,u=u,
                    pulse_accumulator=self.accumulator, direction=self.direction,
                    steer_cap=capped, mask=mask)

    def actuate(self,u):
        """Shared four-frame pulse conversion for rule and learned controllers."""
        c=self.config
        sign = int(np.sign(u))
        if abs(u) < c.deadband_exit:
            self.direction, self.accumulator = 0, 0.
        elif self.direction == 0:
            if abs(u) >= c.deadband_enter:
                self.direction = sign
        elif sign != self.direction:
            if abs(u) >= c.reversal_threshold:
                self.direction, self.accumulator = sign, 0.
            else:
                # Never issue old-direction steering on weak reversed evidence.
                sign = 0
        mask = 1
        if self.direction and sign == self.direction:
            self.accumulator += abs(u)
            if self.accumulator >= c.pulse_threshold:
                mask = 17 if self.direction > 0 else 33
                self.accumulator -= c.pulse_threshold
        capped = mask != 1 and mask == self.last_mask and self.steer_run >= c.max_steer_decisions
        if capped:
            mask = 1
            self.accumulator = min(self.accumulator, c.pulse_threshold*.5)
        self.steer_run = self.steer_run+1 if mask != 1 and mask == self.last_mask else (1 if mask != 1 else 0)
        self.last_mask = mask
        return mask,capped
