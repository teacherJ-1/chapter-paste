import unittest

from chapter_paste.constants import VK_CONTROL, VK_F7, VK_F8, VK_F9, VK_MENU, VK_SHIFT, VK_V
from chapter_paste.hotkeys import AutoAdvanceController


class TestHotkeys(unittest.TestCase):
    def setUp(self):
        self.keys = set()
        self.now = 1.0
        self.controller = AutoAdvanceController(lambda key: key in self.keys, lambda: self.now)

    def poll(self, queue=True, auto=True, suppress=False):
        return self.controller.poll(queue, auto, suppress)

    def test_modifier_filters_for_function_keys(self):
        self.keys.update((VK_CONTROL, VK_F8))
        self.assertEqual(self.poll(), [])
        self.keys.clear()
        self.poll()
        self.keys.update((VK_SHIFT, VK_F7))
        self.assertEqual(self.poll(), [])
        self.keys.clear()
        self.poll()
        self.keys.add(VK_F7)
        self.assertEqual(self.poll(), ["prev"])

    def test_ctrl_v_requires_v_rising_edge_and_release(self):
        self.keys.add(VK_V)
        self.poll()
        self.keys.add(VK_CONTROL)
        self.assertEqual(self.poll(), [])
        self.keys.remove(VK_V)
        self.assertEqual(self.poll(), [])
        self.keys.add(VK_V)
        self.assertEqual(self.poll(), [])
        self.now += 1.0
        self.keys.remove(VK_V)
        self.assertEqual(self.poll(), ["advance_after_paste"])

    def sample(self, *keys, **options):
        self.keys = set(keys)
        return self.poll(**options)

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

    def test_dynamic_delay(self):
        self.controller.set_delay_ms(1400)
        for elapsed, expected in [(0, True), (1.5, False), (1.56, True)]:
            self.now = 1 + elapsed
            self.assertEqual(self.sample(VK_CONTROL, VK_V), [])
            self.assertEqual(self.sample(), ["advance_after_paste"] if expected else [])
