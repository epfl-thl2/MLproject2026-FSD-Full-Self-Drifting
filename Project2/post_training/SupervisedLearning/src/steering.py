"""Optional closed-loop steering-duration limit.

The teacher's recorded turns have a median of roughly 0.3 s, but a frame-level
classifier can keep predicting the same steering class for several consecutive
decisions.  This limiter caps one continuous same-direction steering burst at a
fixed emulator-frame duration and then forces A for the next decision.
"""

from __future__ import annotations

from . import common, dataset


class SteeringLimiter:
    def __init__(self, max_seconds: float = 0.3,
                 fps: float = common.FPS,
                 accelerate_mask: int | None = None):
        self.max_frames = (
            max(1, int(round(float(max_seconds) * fps)))
            if max_seconds and max_seconds > 0 else None
        )
        self.accelerate_mask = (
            None if accelerate_mask is None else int(accelerate_mask)
        )
        self.enabled = (
            self.max_frames is not None and self.accelerate_mask is not None
        )
        self.direction: str | None = None
        self.start_frame: int | None = None

    @classmethod
    def from_class_masks(cls, class_masks, max_seconds: float):
        accelerate = 1 << common.KEY_BITS["a"]
        allowed = (
            accelerate if accelerate in {int(mask) for mask in class_masks}
            else None
        )
        return cls(max_seconds=max_seconds, accelerate_mask=allowed)

    def reset(self) -> None:
        self.direction = None
        self.start_frame = None

    def apply(self, mask: int, frame_now: int) -> tuple[int, bool]:
        """Return (executed_mask, overridden).

        Only consecutive steering in the same direction is capped.  Changing
        direction starts a new burst, so an S-bend is still possible.
        """
        mask = int(mask)
        if not self.enabled:
            return mask, False
        category = dataset.category_of(mask)
        if category not in ("left", "right"):
            self.reset()
            return mask, False
        frame_now = int(frame_now)
        if self.direction != category or self.start_frame is None:
            self.direction = category
            self.start_frame = frame_now
            return mask, False
        if frame_now - self.start_frame >= self.max_frames:
            self.reset()
            return int(self.accelerate_mask), True
        return mask, False
