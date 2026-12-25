import json
import os
import tempfile
import unittest
from unittest.mock import patch

from chapter_paste.parser import Chapter, build_queue
from chapter_paste.state import ProgressStore, _source_key


class TestProgressStore(unittest.TestCase):
    def test_atomic_save_schema_recovery_and_temp_cleanup(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = tmp.name
        path = os.path.join(root, "state.json")
        store = ProgressStore(path)
        store.save("book", "3step", 2, 1, step_index=3, done=True)
        self.assertFalse(any(name.endswith(".tmp") for name in os.listdir(root)))
        with open(path, encoding="utf-8", newline="") as stream:
            self.assertEqual(json.load(stream)["books"][_source_key("book", "3step")]["idx"], 2)
        self.assertTrue(ProgressStore(path).is_done("book", "3step"))
        for data in ({"books": None}, {"books": {_source_key("book", "3step"): {"idx": "bad"}}}, []):
            with open(path, "w", encoding="utf-8", newline="") as stream:
                json.dump(data, stream)
            recovered = ProgressStore(path)
            self.assertEqual(recovered.get_index("book", "3step", 10), 0)
            self.assertFalse(recovered.is_done("book", "3step"))

    def test_ranges_and_queue_alignment(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = tmp.name
        path = os.path.join(root, "state.json")
        full = build_queue([Chapter(1, "one", "body"), Chapter(2, "two", "body")])
        store = ProgressStore(path)
        store.save("book", "3step", 5, 2, step_index=3, start_ch=1, end_ch=2)
        shifted = build_queue([Chapter(0, "prologue", "body"), Chapter(1, "one", "body"), Chapter(2, "two", "body")])
        self.assertEqual(store.get_index("book", "3step", len(shifted), start_ch=1, end_ch=2, queue=shifted), 8)
        self.assertEqual(store.get_index("book", "3step", len(full), start_ch=1, end_ch=2, queue=full), 5)
        store.save("book", "3step", 1, 1, start_ch=1, end_ch=2)
        self.assertEqual(store.get_index("book", "3step", 6, start_ch=1, end_ch=2), 1)

    def test_multi_volume_duplicate_chapter_alignment(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = os.path.join(tmp.name, "state.json")
        store = ProgressStore(path)
        vol_chapters = [Chapter(1, "Vol1 Ch1", "a"), Chapter(2, "Vol1 Ch2", "b"), Chapter(1, "Vol2 Ch1", "c")]
        store.save("book", "3step", 6, 1, step_index=1, title="Vol2 Ch1")
        shifted = build_queue([Chapter(0, "Prologue", "p")] + vol_chapters)
        self.assertEqual(store.get_index("book", "3step", len(shifted), queue=shifted), 9)

    def test_mode_preference_switch_preserves_target_mode_progress(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = os.path.join(tmp.name, "state.json")
        store = ProgressStore(path)
        store.save("book", "2step", 7, 4, step_index=2)
        store.save("book", "3step", 1, 1, step_index=2)
        store.save_preferences(mode="2step")
        reloaded = ProgressStore(path)
        self.assertEqual(reloaded.last_mode, "2step")
        self.assertTrue(reloaded.has_entry("book", "2step"))
        self.assertEqual(reloaded.get_index("book", "2step", 10), 7)

    def test_windows_replace_transient_permission_error_retries(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = os.path.join(tmp.name, "state.json")
        real_replace = os.replace
        calls = {"n": 0}

        def flaky_replace(src, dst):
            calls["n"] += 1
            if calls["n"] < 3:
                raise PermissionError("locked by antivirus")
            return real_replace(src, dst)

        with patch("chapter_paste.state.os.replace", flaky_replace), patch("chapter_paste.state.time.sleep"):
            store = ProgressStore(path)
            store.save("book", "3step", 4, 2)
        self.assertEqual(calls["n"], 3)
        self.assertEqual(ProgressStore(path).get_index("book", "3step", 10), 4)

    def test_instances_merge_independent_book_updates(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = tmp.name
        path = os.path.join(root, "state.json")
        first, second = ProgressStore(path), ProgressStore(path)
        first.save("a", "3step", 1, 1)
        second.save("b", "3step", 2, 1)
        result = ProgressStore(path)
        self.assertEqual(result.get_index("a", "3step", 10), 1)
        self.assertEqual(result.get_index("b", "3step", 10), 2)

    def test_invalid_preferences_fall_back(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = tmp.name
        path = os.path.join(root, "state.json")
        with open(path, "w", encoding="utf-8", newline="") as stream:
            json.dump({"last_lang": [], "last_theme": "other"}, stream)
        store = ProgressStore(path)
        self.assertEqual((store.last_lang, store.last_theme), ("en", "light"))


if __name__ == "__main__":
    unittest.main()
