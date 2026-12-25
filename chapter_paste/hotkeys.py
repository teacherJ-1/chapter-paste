"""Pure Python state machine for global hotkey actions."""

import time
from typing import Callable, List, Optional, Tuple

from .clipboard import get_async_key_state
from .constants import (
    DEFAULT_DELAY_MS, DEBOUNCE_EXTRA_SEC, MIN_DEBOUNCE_SEC,
    VK_CONTROL, VK_F7, VK_F8, VK_F9, VK_LWIN, VK_MENU, VK_RWIN, VK_SHIFT, VK_V,
)


class AutoAdvanceController:
    """Translate sampled key states into navigation and paste events."""

    def __init__(
        self,
        is_down_fn: Optional[Callable[[int], bool]] = None,
        clock_fn: Callable[[], float] = time.monotonic,
        key_state_fn: Optional[Callable[[int], int]] = None,
    ):
        self.is_down_fn = is_down_fn
        self.key_state_fn = key_state_fn
        self.clock_fn = clock_fn
        self.set_delay_ms(DEFAULT_DELAY_MS)
        self.reset()

    def reset(self) -> None:
        self.ctrl_v_armed = False
        self._prev_v_down = False
        self.prev_f7_down = False
        self.prev_f8_down = False
        self.prev_f9_down = False
        self._primed = False
        self.last_trigger_ts = float("-inf")

    def set_delay_ms(self, delay_ms: int) -> None:
        self.debounce_sec = max(MIN_DEBOUNCE_SEC, delay_ms / 1000.0 + DEBOUNCE_EXTRA_SEC)

    def _sample_key(self, vk_code: int) -> Tuple[bool, bool]:
        if self.key_state_fn is not None:
            raw = int(self.key_state_fn(vk_code))
            return bool(raw & 0x8000), bool(raw & 0x0001)
        if self.is_down_fn is not None:
            return bool(self.is_down_fn(vk_code)), False
        raw = get_async_key_state(vk_code)
        return bool(raw & 0x8000), bool(raw & 0x0001)

    def _edge_pressed(self, down: bool, was_pressed: bool, prev_down: bool) -> bool:
        if prev_down:
            return False
        return down or (self._primed and was_pressed)

    def poll(self, has_queue: bool, auto_enabled: bool, suppress_ctrl_v: bool = False) -> List[str]:
        ctrl, _ = self._sample_key(VK_CONTROL)
        alt, _ = self._sample_key(VK_MENU)
        shift, _ = self._sample_key(VK_SHIFT)
        lwin, _ = self._sample_key(VK_LWIN)
        rwin, _ = self._sample_key(VK_RWIN)
        win = lwin or rwin
        v_down, v_pressed = self._sample_key(VK_V)
        f7, f7_pressed = self._sample_key(VK_F7)
        f8, f8_pressed = self._sample_key(VK_F8)
        f9, f9_pressed = self._sample_key(VK_F9)

        events: List[str] = []
        if has_queue and not ctrl and not alt and not shift and not win:
            if auto_enabled and self._edge_pressed(f7, f7_pressed, self.prev_f7_down):
                events.append("prev")
            if auto_enabled and self._edge_pressed(f8, f8_pressed, self.prev_f8_down):
                events.append("next")
            if self._edge_pressed(f9, f9_pressed, self.prev_f9_down):
                events.append("toggle_auto")

        self.prev_f7_down, self.prev_f8_down, self.prev_f9_down = f7, f8, f9

        if not has_queue or not auto_enabled or suppress_ctrl_v or alt or win or events:
            self.ctrl_v_armed = False
            self._prev_v_down = v_down
            self._primed = True
            return events

        # Disarm if Shift is held while V is down (e.g. Ctrl+Shift+V plain-text paste).
        if shift and v_down:
            self.ctrl_v_armed = False
            self._prev_v_down = v_down
            self._primed = True
            return events

        now = self.clock_fn()
        debounce_ok = (now - self.last_trigger_ts) >= self.debounce_sec
        if ctrl and not shift and not self._prev_v_down and debounce_ok:
            if v_down:
                self.ctrl_v_armed = True
            elif self._primed and v_pressed:
                # Key went down and back up between consecutive polls.
                self.ctrl_v_armed = False
                self.last_trigger_ts = now
                events.append("advance_after_paste")
        if self.ctrl_v_armed and not v_down:
            self.ctrl_v_armed = False
            self.last_trigger_ts = now
            events.append("advance_after_paste")

        self._prev_v_down = v_down
        self._primed = True
        return events
