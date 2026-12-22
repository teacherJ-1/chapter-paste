import unittest
from unittest.mock import patch

from chapter_paste import clipboard
from chapter_paste.clipboard import KeyEdgeTracker, set_clipboard_text


class FakeRoot:
    def __init__(self):
        self.value = None
        self.idle_updates = 0

    def clipboard_clear(self):
        self.value = ""

    def clipboard_append(self, value):
        self.value += value

    def update_idletasks(self):
        self.idle_updates += 1

    def update(self):
        raise AssertionError("full event loop update must not be used")


class TestClipboard(unittest.TestCase):
    def test_non_windows_normalizes_and_strips_nul(self):
        root = FakeRoot()
        with patch.object(clipboard, "IS_WINDOWS", False):
            self.assertTrue(set_clipboard_text("a\x00\r\nb\rc", root))
        self.assertEqual(root.value, "a\nb\nc")
        self.assertEqual(root.idle_updates, 1)

    def test_key_edge_and_reset(self):
        state = {1: False}
        tracker = KeyEdgeTracker(lambda key: state.get(key, False))
        self.assertFalse(tracker.just_pressed(1))
        state[1] = True
        self.assertTrue(tracker.just_pressed(1))
        self.assertFalse(tracker.just_pressed(1))
        tracker.reset()
        self.assertTrue(tracker.just_pressed(1))


if __name__ == "__main__":
    unittest.main()
