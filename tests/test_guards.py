import unittest

from chapter_paste.guards import (
    ClipboardOwnershipGuard, WindowLockGuard, find_jump_target,
    parse_delay_input, parse_range_inputs,
)
from chapter_paste.parser import Chapter, build_queue


class TestGuards(unittest.TestCase):
    def test_clipboard_ownership_guard_blocks_unstaged_and_external_changes(self):
        seq = {"value": 10}
        guard = ClipboardOwnershipGuard(seq_fn=lambda: seq["value"])

        # Startup state before explicit copy must not auto-advance.
        self.assertEqual(guard.check_before_advance(), "unstaged")

        guard.mark_staged()
        self.assertTrue(guard.staged)
        self.assertEqual(guard.check_before_advance(), "ok")

        # Another app writes to the clipboard -> sequence advances -> pause without clobbering.
        seq["value"] = 11
        self.assertEqual(guard.check_before_advance(), "external")
        self.assertFalse(guard.staged)
        self.assertEqual(guard.check_before_advance(), "unstaged")

        # Re-staging restores ownership.
        guard.mark_staged()
        self.assertEqual(guard.check_before_advance(), "ok")

    def test_window_lock_guard_immediate_lock_arm_and_invalidation(self):
        valid = {100: True, 200: True}
        titles = {100: "Chrome - Writer Studio Publishing Page", 200: "VS Code"}
        lock = WindowLockGuard(valid_fn=lambda h: valid.get(h, False), title_fn=lambda h: titles.get(h, ""))
        lock.own_hwnd = 999

        # Disabled lock allows everything.
        self.assertEqual(lock.allow_paste(200), (True, None, None))

        # Toggle with no prior external window arms lock for next paste.
        self.assertEqual(lock.toggle(), ("armed", None))
        self.assertEqual(lock.allow_paste(999), (False, None, None))
        allowed, status, title = lock.allow_paste(100)
        self.assertTrue(allowed)
        self.assertEqual(status, "locked")
        self.assertTrue(title.startswith("Chrome - Writer"))
        self.assertEqual(lock.locked_hwnd, 100)

        # Unrelated window paste is ignored.
        self.assertEqual(lock.allow_paste(200), (False, "ignored", None))
        # Target window paste succeeds.
        self.assertEqual(lock.allow_paste(100), (True, None, None))

        # Closing locked window allows re-locking cleanly on next external paste.
        valid[100] = False
        allowed, status, title = lock.allow_paste(200)
        self.assertEqual((allowed, status, title), (True, "locked", "VS Code"))

        # Toggle off clears lock; observing window then toggling on locks immediately.
        self.assertEqual(lock.toggle(), ("off", None))
        lock.observe_foreground(999)
        lock.observe_foreground(200)
        self.assertEqual(lock.toggle(), ("locked", "VS Code"))

    def test_find_jump_target_decimal_and_multi_volume_cycling(self):
        chapters = [
            Chapter(1, "Vol1 Ch1", "a"),
            Chapter(1, "Side", "s", sub_number="5"),
            Chapter(2, "Vol1 Ch2", "b"),
            Chapter(1, "Vol2 Ch1", "c"),
        ]
        queue = build_queue(chapters, mode="2step")
        self.assertEqual(find_jump_target(queue, 0, "1.5"), (2, None))
        self.assertEqual(find_jump_target(queue, 0, "1"), (2, None))
        self.assertEqual(find_jump_target(queue, 2, "1"), (6, None))
        self.assertEqual(find_jump_target(queue, 6, "1"), (0, None))
        self.assertEqual(find_jump_target(queue, 0, "99"), (None, "not_found"))
        self.assertEqual(find_jump_target(queue, 0, "abc"), (None, "invalid"))
        self.assertEqual(find_jump_target(queue, 0, ""), (None, "invalid"))

    def test_range_and_delay_input_parsing(self):
        self.assertEqual(parse_range_inputs("", ""), (None, None, True))
        self.assertEqual(parse_range_inputs("1", "10"), (1, 10, True))
        self.assertEqual(parse_range_inputs("10", "5"), (None, None, False))
        self.assertEqual(parse_range_inputs("-1", "5"), (None, None, False))
        self.assertEqual(parse_range_inputs("a", "5"), (None, None, False))

        self.assertEqual(parse_delay_input("140"), 140)
        self.assertIsNone(parse_delay_input("10"))
        self.assertIsNone(parse_delay_input("9999"))
        self.assertIsNone(parse_delay_input("fast"))


if __name__ == "__main__":
    unittest.main()
