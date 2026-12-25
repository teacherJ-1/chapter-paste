import unittest

from chapter_paste.constants import (
    VK_CONTROL, VK_F7, VK_F8, VK_F9, VK_LWIN, VK_MENU, VK_RWIN, VK_SHIFT, VK_V,
)
from chapter_paste.hotkeys import AutoAdvanceController


class TestHotkeys(unittest.TestCase):
    def setUp(self):
        self.keys = set()
        self.now = 1.0
        self.controller = AutoAdvanceController(lambda key: key in self.keys, lambda: self.now)

    def poll(self, queue=True, auto=True, suppress=False):
        return self.controller.poll(queue, auto, suppress)

    def sample(self, *keys, **options):
        self.keys = set(keys)
        return self.poll(**options)

    def test_modifier_filters_for_function_keys(self):
        for mod in (VK_CONTROL, VK_SHIFT, VK_MENU, VK_LWIN, VK_RWIN):
            self.assertEqual(self.sample(mod, VK_F8), [])
            self.assertEqual(self.sample(), [])
        self.assertEqual(self.sample(VK_F7), ["prev"])

    def test_paused_suspends_f7_and_f8_but_allows_f9(self):
        self.assertEqual(self.sample(VK_F7, auto=False), [])
        self.assertEqual(self.sample(auto=False), [])
        self.assertEqual(self.sample(VK_F8, auto=False), [])
        self.assertEqual(self.sample(auto=False), [])
        self.assertEqual(self.sample(VK_F9, auto=False), ["toggle_auto"])

    def test_ctrl_v_requires_v_rising_edge_and_release(self):
        self.assertEqual(self.sample(VK_V), [])
        self.assertEqual(self.sample(VK_CONTROL, VK_V), [])
        self.assertEqual(self.sample(VK_CONTROL), [])
        self.assertEqual(self.sample(VK_CONTROL, VK_V), [])
        self.now += 0.5
        self.assertEqual(self.sample(VK_CONTROL), ["advance_after_paste"])

    def test_ctrl_shift_v_and_win_v_never_trigger_advance(self):
        self.assertEqual(self.sample(VK_CONTROL, VK_SHIFT, VK_V), [])
        self.assertFalse(self.controller.ctrl_v_armed)
        self.assertEqual(self.sample(VK_CONTROL, VK_SHIFT), [])

        # Even if Shift joins while V is still held, disarm cleanly.
        self.assertEqual(self.sample(VK_CONTROL, VK_V), [])
        self.assertTrue(self.controller.ctrl_v_armed)
        self.assertEqual(self.sample(VK_CONTROL, VK_SHIFT, VK_V), [])
        self.assertFalse(self.controller.ctrl_v_armed)
        self.assertEqual(self.sample(), [])

        for win_key in (VK_LWIN, VK_RWIN):
            self.assertEqual(self.sample(VK_CONTROL, win_key, VK_V), [])
            self.assertFalse(self.controller.ctrl_v_armed)
            self.assertEqual(self.sample(), [])

    def test_altgr(self):
        self.assertEqual(self.sample(VK_CONTROL, VK_MENU, VK_V), [])
        self.assertEqual(self.sample(VK_CONTROL, VK_V), [])
        self.assertFalse(self.controller.ctrl_v_armed)
        self.assertEqual(self.sample(), [])

    def test_interruption(self):
        for option in (dict(auto=False), dict(queue=False), dict(suppress=True)):
            self.sample(VK_CONTROL, VK_V)
            self.assertTrue(self.controller.ctrl_v_armed)
            self.assertEqual(self.sample(VK_CONTROL, VK_V, **option), [])
            self.assertFalse(self.controller.ctrl_v_armed)
            self.assertEqual(self.sample(), [])

    def test_fast_220ms_ctrl_v_tab_ctrl_v_cadence_succeeds(self):
        self.now = 10.00
        self.assertEqual(self.sample(VK_CONTROL, VK_V), [])
        self.now = 10.03
        self.assertEqual(self.sample(), ["advance_after_paste"])
        # 220ms later (well past 180ms debounce at default 140ms delay):
        self.now = 10.22
        self.assertEqual(self.sample(VK_CONTROL, VK_V), [])
        self.now = 10.25
        self.assertEqual(self.sample(), ["advance_after_paste"])

    def test_dynamic_delay(self):
        self.controller.set_delay_ms(1400)
        for elapsed, expected in [(0.0, True), (1.40, False), (1.45, True)]:
            self.now = 1.0 + elapsed
            self.assertEqual(self.sample(VK_CONTROL, VK_V), [])
            self.assertEqual(self.sample(), ["advance_after_paste"] if expected else [])

    def test_press_history_bit_catches_sub_poll_taps_and_ignores_unprimed_stale_bits(self):
        raw_state = {}
        now = 5.0
        ctrl = AutoAdvanceController(clock_fn=lambda: now, key_state_fn=lambda k: raw_state.get(k, 0))

        # Stale 0x0001 bit on the very first poll after reset must be ignored.
        raw_state = {VK_CONTROL: 0x8000, VK_V: 0x0001, VK_F8: 0x0001}
        self.assertEqual(ctrl.poll(True, True), [])

        # Once primed, a sub-20ms V tap completed between polls fires while Ctrl is held.
        raw_state = {VK_CONTROL: 0x8000, VK_V: 0x0001}
        self.assertEqual(ctrl.poll(True, True), ["advance_after_paste"])

        # Sub-20ms F8 tap between polls fires when unpaused, ignored when paused.
        now = 6.0
        raw_state = {VK_F8: 0x0001}
        self.assertEqual(ctrl.poll(True, False), [])
        raw_state = {VK_F8: 0x0001}
        self.assertEqual(ctrl.poll(True, True), ["next"])


if __name__ == "__main__":
    unittest.main()
