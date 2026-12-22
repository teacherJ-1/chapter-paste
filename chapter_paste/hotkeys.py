"""Pure Python state machine for global hotkey actions."""

import time
from typing import Callable, List

from .clipboard import is_key_down
from .constants import DEFAULT_DELAY_MS, DEBOUNCE_EXTRA_SEC, MIN_DEBOUNCE_SEC, VK_CONTROL, VK_F7, VK_F8, VK_F9, VK_MENU, VK_SHIFT, VK_V


class AutoAdvanceController:
    """Translate sampled key states into navigation and paste events."""

    def __init__(self, is_down_fn: Callable[[int], bool] = is_key_down, clock_fn: Callable[[], float] = time.monotonic):
        self.is_down_fn = is_down_fn
        self.clock_fn = clock_fn
        self.set_delay_ms(DEFAULT_DELAY_MS)
        self.reset()

    def reset(self) -> None:
        self.ctrl_v_armed = False
        self._prev_v_down = False
        self.prev_f7_down = False
        self.prev_f8_down = False
        self.prev_f9_down = False
        self.last_trigger_ts = float("-inf")

    def set_delay_ms(self, delay_ms: int) -> None:
        self.debounce_sec = max(MIN_DEBOUNCE_SEC, delay_ms / 1000.0 + DEBOUNCE_EXTRA_SEC)

    def poll(self, has_queue: bool, auto_enabled: bool, suppress_ctrl_v: bool = False) -> List[str]:
        ctrl = self.is_down_fn(VK_CONTROL)
        alt = self.is_down_fn(VK_MENU)
        shift = self.is_down_fn(VK_SHIFT)
        v_down = self.is_down_fn(VK_V)
        f7 = self.is_down_fn(VK_F7)
        f8 = self.is_down_fn(VK_F8)
        f9 = self.is_down_fn(VK_F9)
        events: List[str] = []
        if has_queue and not ctrl and not alt and not shift:
            if f7 and not self.prev_f7_down:
                events.append("prev")
            if f8 and not self.prev_f8_down:
                events.append("next")
            if f9 and not self.prev_f9_down:
                events.append("toggle_auto")
        self.prev_f7_down, self.prev_f8_down, self.prev_f9_down = f7, f8, f9
        if not has_queue or not auto_enabled or suppress_ctrl_v or alt or events:
            self.ctrl_v_armed = False
            self._prev_v_down = v_down
            return events
        if ctrl and not alt and v_down and not self._prev_v_down and self.clock_fn() - self.last_trigger_ts >= self.debounce_sec:
            self.ctrl_v_armed = True
        if self.ctrl_v_armed and not v_down:
            self.ctrl_v_armed = False
            self.last_trigger_ts = self.clock_fn()
            events.append("advance_after_paste")
        self._prev_v_down = v_down
        return events
